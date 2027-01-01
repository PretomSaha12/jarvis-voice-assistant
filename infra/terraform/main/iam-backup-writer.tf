# The backup-writer identity: what the Jarvis server uses to reach AWS.
#
# A home server has no AWS identity of its own, so one IAM user exists for it.
# The user has one permission: assume the backup-writer role, which gives
# one-hour credentials. AWS also lets every IAM user make sessions of its own
# that last up to 36 hours (GetSessionToken; no policy can forbid it), and those
# go on after the key is disabled. That is why the emergency stop denies at the
# role first.
#
# Terraform never creates the user's access key, so no secret enters the state
# file; the owner creates and rotates the key by hand.
#
# The role is write-only: it can add objects under one prefix of the backup
# bucket and send the heartbeat metric. It cannot read, list or delete anything.
resource "aws_iam_user" "server_exporter" {
  name = "jarvis-home-exporter"
  path = "/jarvis/"
}

data "aws_iam_policy_document" "backup_writer_trust" {
  statement {
    sid     = "ServerExporterOnly"
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "AWS"
      identifiers = [aws_iam_user.server_exporter.arn]
    }
  }
}

resource "aws_iam_role" "backup_writer" {
  name                 = "jarvis-backup-writer"
  path                 = "/jarvis/"
  description          = "Write-only: scrubbed config backups and the gateway heartbeat."
  assume_role_policy   = data.aws_iam_policy_document.backup_writer_trust.json
  max_session_duration = 3600
}

data "aws_iam_policy_document" "backup_writer" {
  statement {
    sid       = "PutScrubbedConfigOnly"
    effect    = "Allow"
    actions   = ["s3:PutObject"]
    resources = ["${aws_s3_bucket.backup.arn}/${local.backup_prefix}/*"]
  }

  # PutMetricData has no resource-level permissions, so the namespace condition
  # is what limits it to the Jarvis heartbeat.
  statement {
    sid       = "PutHeartbeatMetricOnly"
    effect    = "Allow"
    actions   = ["cloudwatch:PutMetricData"]
    resources = ["*"]

    condition {
      test     = "StringEquals"
      variable = "cloudwatch:namespace"
      values   = [local.heartbeat_namespace]
    }
  }
}

resource "aws_iam_role_policy" "backup_writer" {
  name   = "backup-writer"
  role   = aws_iam_role.backup_writer.id
  policy = data.aws_iam_policy_document.backup_writer.json
}

data "aws_iam_policy_document" "server_exporter" {
  statement {
    sid       = "AssumeBackupWriterOnly"
    effect    = "Allow"
    actions   = ["sts:AssumeRole"]
    resources = [aws_iam_role.backup_writer.arn]
  }
}

resource "aws_iam_user_policy" "server_exporter" {
  name   = "assume-backup-writer"
  user   = aws_iam_user.server_exporter.name
  policy = data.aws_iam_policy_document.server_exporter.json
}
