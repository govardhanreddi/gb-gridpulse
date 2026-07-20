dir.create("outputs", showWarnings = FALSE)

demand <- read.csv("data/sample/demand_sample.csv")
demand$settlement_date <- as.Date(demand$settlement_date)
demand$renewable_share_proxy <- (demand$wind_mw + demand$solar_mw) / demand$national_demand_mw
demand$net_demand_proxy_mw <- demand$national_demand_mw - demand$wind_mw - demand$solar_mw

cat("Synthetic sample only — results are illustrative.\n\n")
cat("Correlation between renewable-share proxy and national demand:\n")
print(cor(demand$renewable_share_proxy, demand$national_demand_mw, use = "complete.obs"))

model <- lm(
  national_demand_mw ~ settlement_period + wind_mw + solar_mw,
  data = demand
)
print(summary(model))

png("outputs/r_residual_diagnostics.png", width = 1200, height = 800)
par(mfrow = c(2, 2))
plot(model)
dev.off()

png("outputs/r_demand_by_period.png", width = 1100, height = 650)
plot(
  demand$settlement_period,
  demand$national_demand_mw,
  xlab = "Settlement period",
  ylab = "National demand (MW)",
  main = "Synthetic sample: demand by settlement period",
  pch = 19,
  col = "steelblue"
)
lines(lowess(demand$settlement_period, demand$national_demand_mw), col = "firebrick", lwd = 2)
dev.off()
