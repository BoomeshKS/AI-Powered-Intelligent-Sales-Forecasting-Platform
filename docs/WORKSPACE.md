# SalesGenie workspace guide

[Project home](../README.md) · [Demo walkthrough](DEMO.md) · [Contact sync](OPERATIONS.md#hubspot-contact-sync)

## Entering SalesGenie

The sign-in page opens in morning light. Move the pointer toward the form to see sunset and a starry sky. Move back to the left to restore morning. On touchscreens, swipe across the sky. The mountain video loops while visible. Use **Pause animation** beside the text size control to pause playback. The system reduced-motion setting disables the camera drift, card tilt and automatic card cycling.

The floating cards use sample figures and make no sales-data requests. Click or tap the top card to advance, swipe on the deck, use the arrow keys while focused, or select a dot. A valid session opens the workspace directly.

Both **Sign in with email** and **Try voice entry** reveal the **Welcome back** form in place. The mountain keeps playing. **Back** brings the options back. With voice entry, allow the microphone and say “Open my workspace” or “Sign in” to focus the email field. “Open the manager workspace” also selects the Manager label. The three workspace shortcuts provide the same choice by click. Every account still requires credentials and receives its permissions from the server.

Voice entry uses the browser's [SpeechRecognition](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition) on localhost or HTTPS, with English (India) and English (US) options. It needs no additional API key. Your browser may process speech online. SalesGenie keeps no pre-login audio or transcript. Say “Cancel”, press Escape or choose **Stop listening** to stop. **Sign in with email** works even if recognition is unavailable or permission is denied.

## Using the interactive workspace

- **Command Center** keeps the animated mountain and the floating scroll-controlled orb. The morning, afternoon and evening lighting follows the device clock. Reduced motion pauses decorative movement. Switch the daily briefing between Products, Follow-ups, Sales and Team to see the corresponding records.
- **Search workspace** opens with Ctrl+K or Cmd+K, or from More on mobile. Search pages, companies, contacts, products, representatives or categories. Selecting a product, representative or category opens a fresh report filtered to that selection.
- **Charts** have a focus button for presentations. Press Escape to return. Compare profit against sales, explore the category ring, and switch the forecast chart's history range without changing the forecast horizon.
- **Leads and Sales records** offer Pipeline and Table views. Moving a card or changing its stage saves to the workspace. Lead stages and deal outcomes are tracked independently. In **Sales records → Deals → Simulator**, explore a saved deal or a custom INR amount without writing changes. The preset probabilities are examples. A saved probability, when available, is the starting point for an open deal.

The frontend bundles its dependencies locally. The interface uses Lucide, Radix UI, cmdk, DM Sans and custom React/CSS. See [frontend notices](../frontend/public/assets/third-party-notices.txt) and the [demonstration guide](DEMO.md). To test just the new workflows after building, run `python -m backend.tests.browser_journey --upgrades-only` with Playwright and Chromium installed.

## Import and report

In **Sales records**, select a CSV, map its columns, preview it and commit the validated rows. The example invoice template and deterministic 26-week fixture are under `frontend/public/templates`. Import the fixture into an empty account. The seeded account already contains these reference IDs. Product catalog edits preserve transaction-time costs. Closing an opportunity updates the pipeline. Only invoice lines contribute recognized revenue.

The **Report filters** panel applies the same selection to aggregate sales, supported breakdowns and transaction CSV downloads. Select a representative or a product in a ranking to inspect its invoice lines. **Team performance** includes revenue targets. **Sales forecasting** supports revenue, gross profit, units and won deals at 1, 4 and 8 weeks. Open the chart's period slider to inspect exact values.

## Accessibility and charts

Use **Aa** on the sign-in screen or the workspace header, or open **Settings → Accessibility**. Set text from 90% to 150% in 10% steps or reset to 100%. The preference is stored in this browser and also applies to Phone view.

The microphone opens **Voice access**. Choose English (India) or English (US), then **Start listening**. Try “Open leads”, “Show charts”, “Larger text”, “Search for Atlas” or “Open settings”. Press Escape or say “Stop listening”. Listening also ends after 45 seconds without a recognized command, when a dialog opens or when the tab is hidden. Voice commands cannot import contacts, send messages or delete data.

Voice access uses the browser's [Web Speech API](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition) on HTTPS or localhost. No API key is needed. Support varies and your browser may send audio to its recognition service. Use **Type a command** for unsupported browsers or sensitive searches. Meeting transcription and the spoken welcome are separate features.

In **Command Center → Sales breakdown**, switch the sales mix between category, product and representative. Select a legend entry to open the matching sales records. For more than six groups, the chart combines smaller groups under **Other**. The scatter plot identifies products with different shapes and colors. Use the invoice picker and heatmap cells to read exact values.
