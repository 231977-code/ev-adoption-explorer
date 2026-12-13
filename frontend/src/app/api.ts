// Address of the Flask back end. The browser runs on the host computer,
// so it reaches the back end through the published port 5000.
export const API_URL = 'http://localhost:5000';

export interface InputItem {
  key: string;
  label: string;
  unit: string;
  decimals: number;
  value: number;
  min: number;
  max: number;
  step: number;
}

export interface Profile {
  province: string;
  year: number;
  actual_share: number;
  actual_position: number;
  inputs: InputItem[];
}

export interface Factor {
  key: string;
  label: string;
  value: number;
  effect: 'raises' | 'lowers';
  level: 'low' | 'medium' | 'high';
}

export interface Prediction {
  province: string;
  year: number;
  prediction: number;
  rank: number;
  total: number;
  actual_position: number;
  actual_share: number;
  changed_inputs: string[];
  factors: Factor[];
  all_positions: number[];
}

export interface ModelResult {
  model: string;
  r2: number;
  origin: string;
  in_use: boolean;
}
