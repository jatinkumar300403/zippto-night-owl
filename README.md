# Zippto Night Owl: are late-night orders making or losing money?

Zippto launched 12 AM to 4 AM delivery in 4 cities on 28 September 2026 and waived the delivery fee for a random half of users.
This project checks whether those orders make money and whether free delivery works.

**Answer:** night orders lose ₹21.5 each, while day orders earn ₹97.2. Free delivery raised night orders per user by 14.9%, but
the lift faded to zero by week 8.

**Recommendation:** end free delivery, keep Bengaluru, trial Mumbai for 4 weeks, and pause Hyderabad and Gurugram.

- Live dashboard: ADD_STREAMLIT_LINK
- Report and CFO memo: [report.pdf](report.pdf)

## Where to look

| Deliverable | File |
|---|---|
| 12 questions with answers and queries | [answer_table.md](answer_table.md), [12_questions.sql](12_questions.sql) |
| Data quality | [data_quality.md](data_quality.md), `01_clean.py` |
| Unit economics | [unit_economics.md](unit_economics.md), `03_unit_economics.py` |
| Experiment readout | [experiment_readout.md](experiment_readout.md), `04_experiment.py` |
| Dashboard | `dashboard/app.py` |
| CFO memo and AI judgment | [report.pdf](report.pdf) |

## Run it

1. Put the dataset files in `data/`, with their original names. They are not in this repo because `orders.csv` is large.
2. Run the scripts in order:

```
pip install -r requirements.txt
python 01_clean.py
python 02_questions.py
python 03_unit_economics.py
python 04_experiment.py
python 05_build_dashboard_data.py
```

3. Open the dashboard. This works without steps 1 and 2, because its data file is included:

```
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

## Main assumptions

- Night is 00:00 to 04:00 IST. Only delivered, non-test orders count.
- Margin = 22% of (GMV − discount) + delivery fee − rider − packaging − night store cost. Refunds are not subtracted, matching the
  cost sheet, but their effect is tested separately.
- Night store cost is ₹2,300 per night-enabled store per night, including nights with no orders.
- The experiment is analysed per assigned user, whether or not they ordered at night.

## AI use

Built with help from Claude. The report's AI judgment section covers where it helped, how it was checked and where it was wrong.
