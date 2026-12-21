# Aurora 4 evaluation

**Use for synthetic demonstrations only.** The statistical detector produced the best sample F1. The LSTM recognized more event runs at the cost of substantially more false alarms. Forecasting remains exploratory. None of these results measure on-orbit reliability.

## Protocol

The simulator supplies all data. Starting at 2026-01-01 00:00 UTC, 1,800 normal five-minute samples fit the scaler and models. The next 1,080 mixed samples provide validation. A 1,620-sample development segment informed a change to forecasting and is excluded from the final figures. The final 1,620 samples use seed 44. Their 1,597 eligible window endpoints run from 2026-01-16 15:55 through 2026-01-22 04:55 UTC. Of these, 687 are anomalous and 910 are normal. Each mixed segment rotates nine faults with 26 injected steps per 60 samples at severity 0.85. Intermittent communication gaps divide a scenario into multiple labeled events. Missing telemetry is an anomaly. Scenario counts and positive counts differ because inactive intermittent steps retain their scenario names.

Windows contain 12 input and 12 future steps. Windows are constructed after splitting. Adjacent windows within a partition overlap, so metrics are correlated. Each channel uses the training mean and standard deviation with a floor of 0.15. Missing values map to the training mean for network inputs. Model features are measurements only. Rolling summaries, lags, exponential averages, trends and electrical power balance are auxiliary diagnostics. No scenario names, labels or satellite identifiers enter the networks.

The width-32 two-layer LSTM encoder repeats its final state into an LSTM decoder. The anomaly score is the mean squared standardized reconstruction error at the last step. The statistical score is the maximum absolute standardized value. The 48-tree forest uses negative score_samples. Thresholds are the 99th percentiles of scores on fully normal validation input windows. A contaminated recent history can keep reconstruction error high after a fault disappears. The point label switches back immediately, which contributes to false positives.

## Detection results

| Detector | Precision | Recall | F1 | Accuracy | False alarm rate | Average precision | Events hit | Mean delay on hits |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Statistical | 98.12% | 83.41% | 0.902 | 92.17% | 1.21% | 0.934 | 40/42 | 4.25 min |
| LSTM | 81.32% | 89.37% | 0.852 | 86.60% | 15.49% | 0.940 | 42/42 | 4.17 min |
| Isolation Forest | 98.47% | 46.87% | 0.635 | 76.83% | 0.55% | 0.889 | 34/42 | 17.50 min |

A hit is any positive sample inside a contiguous labeled run. Delay starts at the run's first step. A high event hit rate can coexist with poor precision. Confusion matrices in ml/artifacts/metrics.json follow [[TN, FP], [FN, TP]]. Average precision summarizes the precision-recall curve with stepwise weighting.

The maximum sensor reconstruction error per subsystem placed the designated initiating subsystem first on 86.43% and in the top two on 88.70% of 575 LSTM true-positive, non-missing samples. Multiple faults use Power as a single reference, an imperfect scoring convention. This score covers residual ranking only. The dashboard's additional engineering hypotheses have no validated causal accuracy. Its heuristic combines log residual strength, prior flagged duration, number of limit breaches, flagged dependents and a small association term. The dependency graph includes feedback loops. No causal identification assumptions or intervention data justify using DoWhy here.

## Forecast results

A four-head Transformer encoder with learned positions directly predicts 12 future steps. A second variant continues a four-point monotone trend on six slowly changing channels using the median slope. Persistence repeats the current observation. Physical postprocessing clips nonnegative and percentage channels and rounds discrete channels. The neural networks use Adam at 0.004, batch size 64, a 24-epoch ceiling and four-epoch patience. Clean validation MSE selects checkpoints. Uncertainty bands use horizon- and channel-specific 90th percentiles of absolute clean validation errors. These are descriptive bounds, with no coverage guarantee on faults.

| Forecast | Scaled MAE | Scaled RMSE | Predicted first crossings | Exact matches |
|---|---:|---:|---:|---:|
| Transformer | 0.869 | 5.035 | 610 | 0 |
| Transformer + trend | 1.095 | 5.141 | 2,886 | 76 |
| Persistence | 1.406 | 4.565 | 0 | 0 |

The earlier development period also yielded zero exact matches for the plain Transformer out of 600 predicted and 1,272 observed crossings. The correction was added after that finding. The fresh evaluation has 1,331 observed sensor-window crossings. Matching requires an initially in-range continuous channel, the same direction and the same first five-minute step. Missing current or target measurements are excluded. The hybrid matched 5.71% of observed crossings and 2.63% of its predictions. Timing errors count as misses. Overlapping windows can count the same physical transition several times.

Only 61 windows had any exact match with the hybrid. Their mean earliest matching lead was 10.49 minutes. **This is a conditional timing statistic, not a general warning time.** Both other methods had no measurable matched lead. The hybrid generates many spurious crossings when normal trends reverse. Persistence has the best scaled RMSE. No validated probability of failure or remaining useful life can be inferred from these data. The UI uses projected crossings as experimental risk indicators. Native-unit channel errors are in the JSON report.

## Operational interpretation

Subsystem health starts at 100. Subtract weighted penalties for local detection, limit breaches (0.65 per breach capped at 1), recent flagged fraction, any forecast crossing, incomplete or delayed data, and unavailable link or sensor. Default maximum penalties are 35, 23, 12, 10, 10 and 10. Clamp at zero. Completely unavailable subsystems have no score. Overall health is the weighted mean over available subsystems, using 2, 2, 1, 1, 1 and 1 in schema order. Always inspect coverage alongside health. The five default bands begin at 90, 75, 50, 25 and 0.

Cooldown grouping is per satellite, run and subsystem. Consecutive detections update the last observed sample. An escalation can reopen a closed incident. Forecast-only notices are informational. A complete sensor outage or subsystem score below 40 produces a critical alert when flagged. Other limit violations are high priority. This is a demonstration policy. Neither limits nor weights have mission approval.

TreeSHAP values describe mean absolute contributions to forest path length on every eighth test window. Local reconstruction residuals explain the LSTM. They do not explain a forest decision. Drift is a descriptive standardized mean shift. Recent simulation disagreement uses known labels and is unavailable for uploaded data. No automatic retraining is enabled.
