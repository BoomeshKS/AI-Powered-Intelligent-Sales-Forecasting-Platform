export const STAGE_COLORS = {
  New: "sky", Contacted: "indigo", Qualified: "violet", Proposal: "amber",
  Negotiation: "aqua", "Closed Won": "jade", "Closed Lost": "rose",
};

export const SCORE_BANDS = [
  { name: "Low", min: 0, max: 39, color: "rose" },
  { name: "Developing", min: 40, max: 59, color: "amber" },
  { name: "Strong", min: 60, max: 79, color: "violet" },
  { name: "Priority", min: 80, max: 100, color: "jade" },
];

export function scoreDistribution(leads) {
  return SCORE_BANDS.map(band => ({
    ...band, label: `${band.min}–${band.max}`,
    count: leads.filter(lead=>Number.isFinite(lead.latest_score)
      && lead.latest_score >= band.min && lead.latest_score <= band.max).length,
  }));
}

export function chartSeries(color) {
  return { "--series-color": `var(--chart-${color})` };
}

