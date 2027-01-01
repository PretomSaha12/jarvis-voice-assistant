# The cost guard. This is the first AWS resource of the project: the state
# bucket in state.tf depends on it, and everything else depends on that bucket.
#
# Limit for the whole project: AWS costs at most $10 a month in total.
# The budget has no cost filter, so it counts every service in the account.
# AWS Budgets only sends e-mail. It does not stop spending, and its figures can
# be up to a day behind.
#
# Credits and refunds are left out. AWS counts both by default, and a new account
# gets $100 in credits or more: spending paid from them would show as $0, and no
# e-mail would come until they are used up. So an e-mail can arrive while the
# bill still says $0. Defaults:
# https://docs.aws.amazon.com/aws-cost-management/latest/APIReference/API_budgets_CostTypes.html
resource "aws_budgets_budget" "monthly_total" {
  name         = "jarvis-monthly-total"
  budget_type  = "COST"
  limit_amount = "10"
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  cost_types {
    include_credit = false
    include_refund = false
  }

  # Warning: actual spend has passed $5.
  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 5
    threshold_type             = "ABSOLUTE_VALUE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.alert_email]
  }

  # Limit: actual spend has passed $10.
  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 10
    threshold_type             = "ABSOLUTE_VALUE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.alert_email]
  }

  # Early warning: AWS forecasts that the month will end above $10. AWS makes no
  # forecast before it has about five weeks of usage, so until then only the two
  # alerts above work.
  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 10
    threshold_type             = "ABSOLUTE_VALUE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = [var.alert_email]
  }
}
