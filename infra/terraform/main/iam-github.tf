# GitHub Actions signs in through OIDC: GitHub issues a short-lived token for
# each run and AWS exchanges it for one-hour credentials. No AWS key is stored
# in GitHub. The role can only read what `terraform plan` needs; it cannot
# change anything, so CI can never apply.
resource "aws_iam_openid_connect_provider" "github" {
  count = var.create_github_oidc_provider ? 1 : 0

  url            = local.github_oidc_url
  client_id_list = ["sts.amazonaws.com"]

  # GitHub's published certificate thumbprints. AWS now checks GitHub's
  # certificate against its own trust store and ignores these; they are kept
  # for provider versions that still require the argument.
  thumbprint_list = [
    "6938fd4d98bab03faadb97b34396831e3780aea1",
    "1c58a3a8518e8759bf075b76b750d4f2df264fcd",
  ]
}

data "aws_iam_openid_connect_provider" "github" {
  count = var.create_github_oidc_provider ? 0 : 1

  url = local.github_oidc_url
}

locals {
  github_oidc_provider_arn = var.create_github_oidc_provider ? aws_iam_openid_connect_provider.github[0].arn : data.aws_iam_openid_connect_provider.github[0].arn
}

data "aws_iam_policy_document" "github_plan_trust" {
  statement {
    sid     = "GitHubActionsThisRepositoryOnly"
    effect  = "Allow"
    actions = ["sts:AssumeRoleWithWebIdentity"]

    principals {
      type        = "Federated"
      identifiers = [local.github_oidc_provider_arn]
    }

    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }

    # Exact matches only: pull requests of this repository, and manual runs on main.
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:sub"

      values = [
        "repo:${local.github_subject}:pull_request",
        "repo:${local.github_subject}:ref:refs/heads/main",
      ]
    }
  }
}

resource "aws_iam_role" "github_plan" {
  name                 = "jarvis-github-terraform-plan"
  path                 = "/jarvis/"
  description          = "Read-only role for terraform plan in GitHub Actions (OIDC)."
  assume_role_policy   = data.aws_iam_policy_document.github_plan_trust.json
  max_session_duration = 3600
}

# Every action is named and, where AWS allows it, tied to one resource.
# The role reads the bucket's settings but has no s3:GetObject on the backup
# bucket, so it cannot read a backup. CI plans with -lock=false, so it needs no
# write to the state bucket either.
data "aws_iam_policy_document" "github_plan" {
  statement {
    sid       = "ListStateBucket"
    effect    = "Allow"
    actions   = ["s3:ListBucket"]
    resources = ["arn:aws:s3:::${local.state_bucket_name}"]
  }

  statement {
    sid       = "ReadMainState"
    effect    = "Allow"
    actions   = ["s3:GetObject"]
    resources = ["arn:aws:s3:::${local.state_bucket_name}/${local.state_key}"]
  }

  statement {
    sid    = "ReadBackupBucketSettings"
    effect = "Allow"

    actions = [
      "s3:GetAccelerateConfiguration",
      "s3:GetBucketAcl",
      "s3:GetBucketCORS",
      "s3:GetBucketLocation",
      "s3:GetBucketLogging",
      "s3:GetBucketObjectLockConfiguration",
      "s3:GetBucketOwnershipControls",
      "s3:GetBucketPolicy",
      "s3:GetBucketPublicAccessBlock",
      "s3:GetBucketRequestPayment",
      "s3:GetBucketTagging",
      "s3:GetBucketVersioning",
      "s3:GetBucketWebsite",
      "s3:GetEncryptionConfiguration",
      "s3:GetLifecycleConfiguration",
      "s3:GetReplicationConfiguration",
      "s3:ListBucket",
    ]

    resources = [aws_s3_bucket.backup.arn]
  }

  statement {
    sid    = "ReadJarvisRoles"
    effect = "Allow"

    actions = [
      "iam:GetRole",
      "iam:GetRolePolicy",
      "iam:ListAttachedRolePolicies",
      "iam:ListRolePolicies",
    ]

    resources = [
      aws_iam_role.github_plan.arn,
      aws_iam_role.backup_writer.arn,
    ]
  }

  statement {
    sid    = "ReadServerExporterUser"
    effect = "Allow"

    actions = [
      "iam:GetUser",
      "iam:GetUserPolicy",
      "iam:ListAttachedUserPolicies",
      "iam:ListUserPolicies",
    ]

    resources = [aws_iam_user.server_exporter.arn]
  }

  statement {
    sid       = "ReadGitHubOidcProvider"
    effect    = "Allow"
    actions   = ["iam:GetOpenIDConnectProvider"]
    resources = [local.github_oidc_provider_arn]
  }

  # Listing providers has no resource-level permission; it returns ARNs only.
  # Needed when create_github_oidc_provider is false.
  statement {
    sid       = "ListOidcProviders"
    effect    = "Allow"
    actions   = ["iam:ListOpenIDConnectProviders"]
    resources = ["*"]
  }

  statement {
    sid    = "ReadHeartbeatAlarm"
    effect = "Allow"

    actions = [
      "cloudwatch:DescribeAlarms",
      "cloudwatch:ListTagsForResource",
    ]

    resources = [aws_cloudwatch_metric_alarm.gateway_heartbeat.arn]
  }

  statement {
    sid    = "ReadAlertTopic"
    effect = "Allow"

    actions = [
      "sns:GetSubscriptionAttributes",
      "sns:GetTopicAttributes",
      "sns:ListTagsForResource",
    ]

    resources = [
      aws_sns_topic.alerts.arn,
      "${aws_sns_topic.alerts.arn}:*",
    ]
  }
}

resource "aws_iam_role_policy" "github_plan" {
  name   = "terraform-plan-read-only"
  role   = aws_iam_role.github_plan.id
  policy = data.aws_iam_policy_document.github_plan.json
}
