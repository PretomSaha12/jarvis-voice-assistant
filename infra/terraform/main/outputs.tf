output "github_plan_role_arn" {
  description = "Set this as the GitHub Actions variable AWS_PLAN_ROLE_ARN."
  value       = aws_iam_role.github_plan.arn
}

output "backup_bucket_name" {
  description = "The bucket name that the exporter on the server is given."
  value       = aws_s3_bucket.backup.bucket
}

output "backup_writer_role_arn" {
  description = "The role_arn of the jarvis-backup-writer profile on the server."
  value       = aws_iam_role.backup_writer.arn
}

output "server_exporter_user_name" {
  description = "The IAM user whose access key the owner creates by hand."
  value       = aws_iam_user.server_exporter.name
}

output "alerts_topic_arn" {
  description = "The SNS topic that e-mails when the heartbeat alarm changes state."
  value       = aws_sns_topic.alerts.arn
}

output "heartbeat_alarm_name" {
  description = "The CloudWatch alarm that fires when the gateway stops."
  value       = aws_cloudwatch_metric_alarm.gateway_heartbeat.alarm_name
}
