# Demo walkthrough

About five minutes. It uses made-up messages from an online shop whose delivery problems grow week
by week.

## Before you start

1. Set up and start the app as described in the [README](../README.md).
2. Open http://localhost:3000. If the database or the backend isn't
   running, the dashboard says so. If the **Analyze** button is missing once you have imported a file,
   add your Gemini key to `.env`.
3. Analyze the data in advance. Import `data/sample_requests.csv`, then analyze all of it. This
   takes about 3 minutes and 26 Gemini calls.

Keep `data/sample_small.csv` for the live part. It has 10 messages and normally takes one call.

## Walkthrough

| Step | Do this | Point out |
| --- | --- | --- |
| 1 | Open **Imports** and choose `sample_small.csv` | The app suggests the columns and shows what it will import before saving |
| 2 | Import it, go to the **Dashboard** and click **Analyze** | Progress is live, and finished results are saved along the way |
| 3 | Read the headline and look at the weekly chart | Delivery requests roughly tripled. Python calculates this, not the AI |
| 4 | Choose **Priority** in the chart below and click the **Critical** bar | Every bar opens the matching requests |
| 5 | Choose a request about a hot battery or an electric shock. It opens beside the list | The AI explains its choice, and a person is asked to check it |
| 6 | Click **Accept**, set the status to **In progress** and add a note | The history at the bottom records each step |
| 7 | Open another request and change its priority | The AI's suggestion stays visible beside the correction |
| 8 | Open **Learning** | The correction is in the list, and the AI gets it as an example with the next analysis |
| 9 | Go back to the **Dashboard** | Fewer requests **need a person** |
| 10 | Open **Reports**, choose `sample_requests.csv` and click **Create report** | This takes one Gemini call. Download it as PDF |
| 11 | Open **Actions**, approve one action, then mark it as **Done** | Nothing happens without approval |
| 12 | Open the **Log** | It shows every decision made during the demo |

## If something goes wrong

- **The Gemini limit is reached:** finished results are kept. Continue with the data you analyzed in
  advance.
- **There is no internet:** steps 1, 3 to 9, 11 and 12 still work with that data. Only new analyses
  and reports need Gemini. For step 11, create a report beforehand.
