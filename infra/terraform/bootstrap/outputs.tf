output "budget_name" {
  description = "The monthly budget that guards the whole account."
  value       = aws_budgets_budget.monthly_total.name
}

output "state_bucket_name" {
  description = "Pass this to infra/terraform/main as the backend bucket (backend.hcl)."
  value       = aws_s3_bucket.state.bucket
}
