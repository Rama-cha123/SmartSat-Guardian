# Five-minute demonstration

1. **0:00–0:45** Open Mission Overview. Identify Aster, the Simulated tag, UTC telemetry time and paused state. Click a solar array to inspect electrical readings. Explain that the six scores are weighted engineering indicators.
2. **0:45–1:30** In Simulation Laboratory select AU-01, Processing overload, severity 0.9, 24 samples, one sample per second and seed 42. Press Start. Each tick advances five simulated minutes. Wait for Computing to appear in the hypotheses, then pause while the fault is active.
3. **1:30–2:15** In Anomaly Detection compare the LSTM score with the threshold. In Explainable AI compare observed and reconstructed processor load, latency and errors. Check the other detectors. The simulation label never enters the inference inputs.
4. **2:15–3:00** In Root Cause Analysis select Computing. Explain why a busy processor might affect the payload or downlink. Inspect the evidence before attributing cause. In Predictive Analytics choose a sensor and review bounds. It is valid to see no projected crossing.
5. **3:00–3:45** Open Alerts and Incidents. Search Computing, expand the newest matching incident, add a note, acknowledge it and move it to Investigating. Export a PDF under Reports. Inspect the downloaded report.
6. **3:45–4:30** Open Dataset Management. Download the sample and validate it for AU-01. Review coverage and commit the 80-row thermal sequence. Show the Uploaded tag and thermal readings. Earlier incidents retain their run IDs.
7. **4:30–5:00** Show Model Performance. Contrast the statistical detector's F1 with LSTM event coverage. Explain why the held-out forecast results require further work. In Simulation Laboratory, select Normal and Reset for a fresh paused run. Reset preserves the earlier incident history.

If the fault has already expired, Start the scenario again. To repeat from the same clock, reset with the same seed first.
