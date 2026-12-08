# Cost guardrails. Deliberately created alongside the billable resources rather
# than after them, so there is never a window where spend is possible and
# nothing is watching it.
#
# Both are free. Budgets allows two budgets at no charge, and Cost Anomaly
# Detection has no cost at all.

locals {
  billing_alerts_enabled = var.alert_email != ""

  # AWS allows exactly one SERVICE-dimensional anomaly monitor per account and
  # creates a default one on its own, so creating another fails. Reuse the
  # existing monitor when its ARN is supplied.
  create_anomaly_monitor = local.billing_alerts_enabled && var.existing_anomaly_monitor_arn == ""

  # coalesce errors when every argument is empty, which is the disabled case,
  # so try() supplies the empty fallback rather than a fourth argument.
  anomaly_monitor_arn = try(
    coalesce(
      var.existing_anomaly_monitor_arn,
      one(aws_ce_anomaly_monitor.services[*].arn),
    ),
    "",
  )
}

resource "aws_budgets_budget" "monthly" {
  count = local.billing_alerts_enabled ? 1 : 0

  name         = "${var.name}-monthly"
  budget_type  = "COST"
  limit_amount = tostring(var.budget_limit_usd)
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  # Early warning: still inside budget, but worth a look.
  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.alert_email]
  }

  # The useful one. Fires early in the month if the run rate is trending over,
  # rather than telling you after the money is already spent.
  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = [var.alert_email]
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.alert_email]
  }
}

# A monthly budget only notices a runaway cost once it is a large share of the
# month's total. Anomaly detection catches a sudden per-service spike within a
# day — which is the shape a leaked access key takes.
resource "aws_ce_anomaly_monitor" "services" {
  count = local.create_anomaly_monitor ? 1 : 0

  name              = "${var.name}-service-anomalies"
  monitor_type      = "DIMENSIONAL"
  monitor_dimension = "SERVICE"
}

resource "aws_ce_anomaly_subscription" "services" {
  count = local.billing_alerts_enabled && local.anomaly_monitor_arn != "" ? 1 : 0

  name             = "${var.name}-anomaly-alerts"
  frequency        = "DAILY"
  monitor_arn_list = [local.anomaly_monitor_arn]

  subscriber {
    type    = "EMAIL"
    address = var.alert_email
  }

  # Only alert once an anomaly is worth more than a rounding error, or a
  # handful of cents of noise will train you to ignore these.
  threshold_expression {
    dimension {
      key           = "ANOMALY_TOTAL_IMPACT_ABSOLUTE"
      match_options = ["GREATER_THAN_OR_EQUAL"]
      values        = [tostring(var.anomaly_threshold_usd)]
    }
  }
}
