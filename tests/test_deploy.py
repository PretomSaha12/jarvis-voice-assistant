"""The deployment rules are tests, so a later edit cannot loosen one unnoticed."""
from pathlib import Path
import re
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
TERRAFORM = ROOT / 'infra/terraform'


class ComposeTests(unittest.TestCase):
    def setUp(self):
        self.services = yaml.safe_load((ROOT / 'deploy/compose/docker-compose.yml').read_text())['services']

    def test_every_container_is_locked_down(self):
        for name, service in self.services.items():
            with self.subTest(name):
                self.assertIs(service['read_only'], True)
                self.assertEqual(service['cap_drop'], ['ALL'])
                self.assertIn('no-new-privileges:true', service['security_opt'])
                self.assertNotIn(service['user'].split(':')[0], ('0', 'root'))
                self.assertFalse({'privileged', 'network_mode', 'pid', 'cap_add', 'devices'} & set(service))
                self.assertNotIn('docker.sock', str(service.get('volumes', '')))

    def test_only_the_gateway_has_a_port_and_only_on_the_private_address(self):
        self.assertEqual([name for name, service in self.services.items() if 'ports' in service], ['gateway'])
        for port in self.services['gateway']['ports']:
            self.assertTrue(port.startswith('${TAILNET_IP:?'), port)

    def test_keys_come_from_the_environment_and_are_required(self):
        for service in self.services.values():
            for name, value in service.get('environment', {}).items():
                if 'KEY' in name:
                    self.assertRegex(value, r'^\$\{[A-Z_]+:\?')


class KubernetesTests(unittest.TestCase):
    def setUp(self):
        self.objects = [item for path in sorted((ROOT / 'deploy/k3s').glob('*.yaml'))
                        for item in yaml.safe_load_all(path.read_text())]

    def kind(self, kind):
        return [item for item in self.objects if item['kind'] == kind]

    def test_pods_meet_the_restricted_level(self):
        self.assertEqual(self.kind('Namespace')[0]['metadata']['labels']['pod-security.kubernetes.io/enforce'], 'restricted')
        for deployment in self.kind('Deployment'):
            pod = deployment['spec']['template']['spec']
            self.assertIs(pod['securityContext']['runAsNonRoot'], True)
            self.assertIs(pod['automountServiceAccountToken'], False)
            for container in pod['containers']:
                self.assertEqual(container['securityContext'], {
                    'allowPrivilegeEscalation': False, 'readOnlyRootFilesystem': True, 'capabilities': {'drop': ['ALL']}})
                self.assertIn('limits', container['resources'])
                self.assertNotIn('hostPort', str(container))

    def test_everything_is_closed_first_and_nothing_is_open_to_all(self):
        policies = {item['metadata']['name']: item['spec'] for item in self.kind('NetworkPolicy')}
        self.assertEqual(policies.pop('deny-all'), {'podSelector': {}, 'policyTypes': ['Ingress', 'Egress']})
        for name, spec in policies.items():
            for rule in spec.get('egress', []) + spec.get('ingress', []):
                self.assertTrue(rule.get('ports'), name)
                self.assertTrue(rule.get('to') or rule.get('from'), name)
        self.assertEqual({item['spec']['type'] for item in self.kind('Service')}, {'ClusterIP'})


class TerraformTests(unittest.TestCase):
    def setUp(self):
        self.text = {str(path.relative_to(TERRAFORM)): path.read_text() for path in TERRAFORM.rglob('*.tf')}
        self.all = '\n'.join(self.text.values())

    def test_the_budget_comes_first(self):
        self.assertIn('depends_on = [aws_budgets_budget.monthly_total]', self.text['bootstrap/state.tf'])
        self.assertRegex(self.text['bootstrap/budgets.tf'], r'limit_amount\s+= "10"')

    def test_every_bucket_is_private_encrypted_versioned_and_tls_only(self):
        buckets = re.findall(r'resource "aws_s3_bucket" "(\w+)"', self.all)
        self.assertEqual(sorted(buckets), ['backup', 'state'])
        for name in buckets:
            for kind in ('public_access_block', 'server_side_encryption_configuration', 'versioning', 'policy'):
                self.assertIn(f'resource "aws_s3_bucket_{kind}" "{name}"', self.all)
        self.assertEqual(self.all.count('aws:SecureTransport'), 2)

    def test_no_stored_key_no_managed_policy_no_wildcard_action(self):
        self.assertNotIn('resource "aws_iam_access_key"', self.all)
        self.assertNotIn('policy_attachment', self.all)
        for block in re.split(r'\n  statement \{', self.all)[1:]:
            if re.search(r'effect\s+= "Allow"', block):
                actions = re.search(r'actions\s+= \[(.*?)\]', block, re.S).group(1)
                self.assertNotIn('*', actions)

    def test_only_placeholders_are_in_git(self):
        for path in TERRAFORM.rglob('*.example'):
            self.assertEqual(set(re.findall(r'\d{12}', path.read_text())), {'000000000000'})
        self.assertEqual([p for p in TERRAFORM.rglob('*') if p.suffix in ('.tfstate', '.tfvars')], [])


if __name__ == '__main__':
    unittest.main()
