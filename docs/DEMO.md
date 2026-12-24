# Final demonstration

Allow about six minutes. Use the explicitly seeded development workspace. Its invoices, names and targets are fixtures.

## Before signing in

Move the pointer from the left edge toward the sign-in form to turn morning into a starry night. Move back, tilt the floating cards and click the top card to change the sample metric. From **Your sales, in focus.**, choose **Try voice entry** to open the **Welcome back** form. Allow microphone access and say “Open my workspace” to focus the email field. Use **Back** and select **Sign in with email** to show how the panel changes while the landscape keeps playing. Sign in with the development demo account. The authenticated account determines the role.

## One-minute interactive preview

1. Open **Command Center** and select **Team** in the daily briefing. Check the leading representative, then switch to **Products** to see the highest-selling product.
2. In **Sales by product** choose **Compare profit**, then the expand icon. Highlight a bar and press Escape. The chart tour and record links remain available.
3. Press **Ctrl+K** or **Cmd+K**, type “Sales records” and open it. Under **Deals**, choose **Simulator → Custom scenario** and enter ₹80,000. Switch between Qualified and Proposal. At 30% and 60%, the weighted values are ₹24,000 and ₹48,000. No deal is changed.
4. Return to **Pipeline**. Dragging a card between stages saves an actual change. Use a disposable demo deal for this step. On a phone use the stage selector.

## Full walkthrough

On the sign-in screen, use **Speak my welcome greeting** to control the spoken welcome. After sign-in the greeting uses the local time and account name. **Listen** replays it in browsers with speech support.

For an accessibility demo, use **Aa** to increase text size. Select the microphone and choose **Start listening**. Say “Show charts” and “Stop listening”, then change **Category** to **Product** or **Representative** on the sales mix chart. Show how the shapes and colors in the scatter identify products. Use **Type a command** if microphone access is unavailable. Reset the text size when finished.

For live CRM, use a HubSpot test portal. Open **CRM integrations → Connect HubSpot**, verify read access, select **Preview contacts**, leave one test contact checked and confirm the sync. Check the sync receipt, find the new lead and disconnect. Keep the token off screen. See the [setup instructions](OPERATIONS.md#hubspot-contact-sync).

Open **My profile** from the sign-in greeting, the avatar menu or **More** on mobile. The display name is saved to the signed-in account. Appearance and voice controls are also available here.

1. Sign in with the development demo account in the README. Open **Command Center**. The seeded ledger contains 182 lines and ₹25,67,450 in net sales. Show gross profit, the opportunity pipeline and the due follow-up. The displayed totals will change if the demo workspace has already been edited.
   Scroll to rotate the translucent orb in the center of the screen. It fades at the end of the dashboard. In **Sales breakdown**, choose **Start chart tour**. Scroll through the five chapters, jump to a chart using the guide, and choose **Back to grid** to compare charts side by side. Its leading-product shortcut opens the invoices behind that figure. The three staff portraits are fictional demo illustrations.
   Scroll to **Sales by product** and read the highest bar, then show how much of total net sales its category contributes in the doughnut. Compare representatives, inspect an invoice in **Sales vs. gross profit**, and select a cell in **Monthly sales by category** to read its exact amount. Click a product bar to open its underlying sales records. Reset the report filters before the import.
2. Open **Sales records**, download the one-line CSV template, choose the file and preview it. Commit it once. This example adds ₹2,900 in net sales. Re-upload the identical file to see duplicate prevention. Click the new representative in **Team performance** to reach its invoice. Export the filtered CSV. Reset the filters before forecasting.
3. In **Sales forecasting**, select net sales and four weeks. Generate a forecast. Use the slider to inspect actual and projected weeks and compare the two models’ holdout errors. Switch to profit or units to demonstrate that each measure has its own forecast.
4. Open **Leads**, select a prospect and run **Analyze lead**. Inspect the factors and next action. Generate a draft in **Outreach Studio**, edit it and save it. Update the lead’s stage. The development model is synthetic-trained.
5. In **Conversations**, create a meeting for the same lead and paste a transcript. Review the saved summary and prepare a follow-up draft. Without a live LLM the screen identifies the extractive summary and queues a human review. In **CRM integrations**, preview a Salesforce or HubSpot CSV with external ID and company name before syncing.
6. Refresh a nested lead URL. Restart the backend and reopen the saved meeting, draft, target and forecast. Switch between light and dark appearance. Open **Phone view**, navigate using the bottom bar and open **More** to reach the remaining screens.
7. Sign out. The protected API now requires a new session. Register a separate account to demonstrate an empty private workspace.

For a fresh historical import demo, create a new account and import **Demo history** from Sales records. The original demo account already contains that fixture.

![Sales breakdown for the 182-line demo ledger, including the product ranking, category mix, representative ranking, invoice scatterplot and monthly heatmap](assets/sales-charts.png)
