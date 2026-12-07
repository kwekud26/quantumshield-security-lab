# QuantumShield interface audit

This document records the v1.1.0 redesign and its validation. The [current README](../README.md)
and [reporting guide](reporting.md) show the v1.2.0 workspace.

## Baseline and redesign

The v1.0.0 landing page showed the execution environment, supported standards, and
sample inventory size. An introductory table explained the available labs, but a
first-time visitor had to choose a destination and determine what to change.
Migration readiness lived on a separate page, so the landing page offered no risk
overview or direct reporting action. On mobile, the introductory copy and stacked
capability cards pushed those instructions below the first viewport.

The redesign puts the executive assessment and two entry actions on the first
screen. A shield mark, consistent navy surfaces, charcoal controls, and teal
selection and focus states give the workspace a stable visual identity. Labels,
counts, and short descriptions explain the metrics. The sidebar separates the labs,
hybrid exchange, assessment, roadmap, reports, and help by task.

| Comparison | Before | After |
| --- | --- | --- |
| Executive landing page | [v1.0.0 desktop](ui-review/before-overview-desktop.png) | [Redesigned desktop](ui-review/after-overview-desktop.png) |
| Mobile landing page | [v1.0.0 at 390 px](ui-review/before-overview-mobile.png) | [Redesigned at 390 px](ui-review/after-overview-mobile.png) |
| Enterprise assessment | [v1.0.0 desktop](ui-review/before-risk-desktop.png) | [Redesigned desktop](ui-review/after-risk-desktop.png) |
| Tablet layout | | [Redesigned at 768 px](ui-review/after-overview-tablet.png) |

[Guided quantum lab](ui-review/after-guided-lab.png) · [Hybrid exchange](ui-review/after-hybrid-desktop.png) · [Migration roadmap](ui-review/after-roadmap-desktop.png) · [Mobile risk assessment](ui-review/after-risk-mobile.png)

## What the dashboard measures

Chrome showed 120 assessed assets, 72 quantum-vulnerable assets, 66 urgent or high
cryptographic uses, 6% declared post-quantum readiness, and 25 assets with retention
overlap on the bundled 10-year scenario. Readiness was six deployed post-quantum
or hybrid uses out of 102 public-key uses. The heatmap added up to 121 inventoried
uses. Severity appears as text and the cells include their counts.

The overview's owner and exposure filters apply to its charts, cards, and downloads.
The assessment and Reports pages retain the full active inventory and planning
horizon across pages. The Roadmap groups actual findings into three work queues.
Its CSV respects the selected owner. The lab describes the planning model and the
limits of the readiness ratio in Help & Documentation.

## Platform decision

Streamlit supports this local workflow through native forms, keyboard-operable
widgets, downloads, and Plotly integration. A small responsive stylesheet and a
presentation module let the app retain the same Python process, local launcher,
Docker image, and tested cryptographic code. A React and TypeScript frontend would
give more control over routing, focus management, responsive data grids, and
long-lived application state. It would also require a Python service API, a
separate build and runtime, and validation of the resulting trust boundaries.

## Accessibility and responsive review

The review applied WCAG 2.2 AA principles for contrast, visible focus, pointer
targets, and reflow. The selected text/background pairs measured 17.11:1 for
primary text, 7.89:1 for muted metric labels, and 10.53:1 for the primary button.
The initial scan caught invalid metric definition-list grouping and missing circuit
image alternative text. The cards now group terms with their descriptions, and
the circuit has a descriptive label and a text version. Dark text on the teal
experiment submit buttons raised the measured hover contrast from 1.67:1 to 9.25:1.
Numerical charts have text labels and downloadable or on-page data alternatives.
[WCAG 2.2](https://www.w3.org/TR/WCAG22/)

Chrome was tested at 1440, 768, 390, and 320 CSS pixels. The overview and risk
assessment had no page-level horizontal scrolling in the narrow-width checks.
The main guided-demo button was 40 CSS pixels high. Its first step opened with
Enter after keyboard focus, and arrow keys changed sliders in the desktop run.
The axe-core WCAG rule checks reported zero violations across all nine desktop
views and the mobile overview. The benchmark and hybrid views were scanned after
real results rendered.

## Functional validation

The [hosted demo verification](public-demo.md#hosted-browser-verification) records
the signed-out walkthrough on Streamlit Community Cloud.

Chrome exercised both executive filters and compared downloaded rows with the
selected view. The guided flow used the existing simulator and crypto engine,
changed the shared horizon, accepted a valid fixture, recovered from an invalid
CSV, and carried the uploaded inventory into Reports. The automated Python
suite passed all 40 tests on Python 3.11 and 3.14. The local Compose health check
and in-container dashboard and hybrid checks passed. Ruff, Bandit, dependency
integrity, and the vulnerability audit also passed.

## Remaining usability limits

Wide inventory tables scroll within their grid on phones. Some chart interactions
and canvas-table controls depend on Streamlit and Plotly. The underlying counts are
also available in text tables or reports. The accessibility review is a browser
spot check with an automated scanner and targeted keyboard steps. Independent
assistive-technology and participant usability tests remain future work.
Session uploads and experiment results last for the current browser session.
