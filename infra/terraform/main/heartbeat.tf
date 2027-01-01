# "Jarvis is down" alert. The server sends one data point per period:
# 1 when the gateway's /health answers, 0 when it does not.
# If the gateway stops, the sum is 0; if the
# whole server stops, no data arrives and that counts as breaching too.
#
# The topic is not KMS-encrypted on purpose: CloudWatch alarms cannot publish to
# a topic that uses the AWS-managed SNS key, and a customer key costs about $1 a
# month. The message holds only the alarm's name and state.
resource "aws_sns_topic" "alerts" {
  name = "jarvis-alerts"
}

# AWS sends a confirmation e-mail. Nothing is delivered until the owner clicks it.
resource "aws_sns_topic_subscription" "alerts_email" {
  topic_arn = aws_sns_topic.alerts.arn
  protocol  = "email"
  endpoint  = var.alert_email
}

resource "aws_cloudwatch_metric_alarm" "gateway_heartbeat" {
  alarm_name        = "jarvis-gateway-heartbeat-missing"
  alarm_description = "The Jarvis gateway sent no healthy heartbeat. Check the server."

  namespace   = local.heartbeat_namespace
  metric_name = local.heartbeat_metric
  statistic   = "Sum"
  period      = var.heartbeat_period_seconds

  comparison_operator = "LessThanThreshold"
  threshold           = 1
  evaluation_periods  = var.heartbeat_missed_periods
  datapoints_to_alarm = var.heartbeat_missed_periods
  treat_missing_data  = "breaching"

  alarm_actions = [aws_sns_topic.alerts.arn]
  ok_actions    = [aws_sns_topic.alerts.arn]
}
