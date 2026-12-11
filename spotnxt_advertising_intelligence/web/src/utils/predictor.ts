import type { RidgeModelExport } from "../types";

export interface PlannerInput {
  daily_spend: number;
  average_order_value: number;
  day_of_week: number;
  industry: string;
  platform: string;
  creative_format: string;
  message_angle: string;
  funnel_stage: string;
}

export function predictPreLaunchRoas(
  model: RidgeModelExport,
  input: PlannerInput
): number {
  const numVals = [
    input.daily_spend,
    Math.log1p(input.daily_spend),
    input.average_order_value,
    input.day_of_week,
    input.day_of_week >= 5 ? 1 : 0,
    2,
    11,
    60,
  ];

  const catVals = [
    input.industry,
    input.platform,
    input.creative_format,
    input.message_angle,
    input.funnel_stage,
    `${input.platform} | ${input.creative_format}`,
    `${input.platform} | ${input.funnel_stage}`,
    `${input.industry} | ${input.message_angle}`,
    `${input.funnel_stage} | ${input.creative_format}`,
  ];

  let score = model.intercept;
  let idx = 0;

  for (let i = 0; i < numVals.length; i++) {
    const z = (numVals[i] - model.num_means[i]) / (model.num_scales[i] || 1);
    score += z * model.coefs[idx++];
  }

  for (let c = 0; c < catVals.length; c++) {
    const cats = model.cat_categories[c];
    for (let k = 0; k < cats.length; k++) {
      if (cats[k] === catVals[c]) {
        score += model.coefs[idx];
      }
      idx++;
    }
  }

  return Math.max(Math.expm1(score), 0);
}
