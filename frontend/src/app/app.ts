import { Component, computed, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { API_URL, InputItem, ModelResult, Prediction, Profile } from './api';

type Tab = 'predict' | 'models' | 'about';

@Component({
  selector: 'app-root',
  imports: [],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  private http = inject(HttpClient);

  protected readonly tab = signal<Tab>('predict');
  protected readonly provinces = signal<string[]>([]);
  protected readonly years = signal<number[]>([]);
  protected readonly province = signal('Firenze');
  protected readonly year = signal(2019);
  protected readonly inputs = signal<InputItem[]>([]);
  protected readonly original = signal<Record<string, number>>({});
  protected readonly result = signal<Prediction | null>(null);
  protected readonly models = signal<ModelResult[]>([]);
  protected readonly loading = signal(false);
  protected readonly connected = signal<boolean | null>(null);
  protected readonly error = signal('');

  protected readonly changedCount = computed(
    () => this.inputs().filter((i) => i.value !== this.original()[i.key]).length,
  );

  protected readonly maxFactor = computed(() => {
    const r = this.result();
    return r ? Math.max(...r.factors.map((f) => Math.abs(f.value)), 0.0001) : 1;
  });

  protected readonly bestR2 = computed(() => Math.max(...this.models().map((m) => m.r2), 0.0001));

  constructor() {
    this.start();
  }

  protected start() {
    this.error.set('');
    this.http.get<{ provinces: string[]; years: number[] }>(`${API_URL}/api/provinces`).subscribe({
      next: (data) => {
        this.connected.set(true);
        this.provinces.set(data.provinces);
        this.years.set(data.years);
        if (!data.provinces.includes(this.province())) this.province.set(data.provinces[0]);
        this.loadProfile();
      },
      error: () => this.offline(),
    });
    this.http.get<{ models: ModelResult[] }>(`${API_URL}/api/models`).subscribe({
      next: (data) => this.models.set(data.models),
      error: () => {},
    });
  }

  protected show(tab: Tab) {
    this.tab.set(tab);
  }

  protected chooseProvince(value: string) {
    this.province.set(value);
    this.loadProfile();
  }

  protected chooseYear(value: string) {
    this.year.set(Number(value));
    this.loadProfile();
  }

  protected setInput(key: string, value: string) {
    this.inputs.update((list) => list.map((i) => (i.key === key ? { ...i, value: Number(value) } : i)));
  }

  protected resetInputs() {
    this.inputs.update((list) => list.map((i) => ({ ...i, value: this.original()[i.key] })));
    this.predict();
  }

  protected predict() {
    const overrides: Record<string, number> = {};
    for (const item of this.inputs()) {
      if (item.value !== this.original()[item.key]) overrides[item.key] = item.value;
    }
    this.loading.set(true);
    this.http
      .post<Prediction>(`${API_URL}/api/predict`, { province: this.province(), year: this.year(), overrides })
      .subscribe({
        next: (data) => {
          this.result.set(data);
          this.loading.set(false);
          this.connected.set(true);
          this.error.set('');
        },
        error: () => this.offline(),
      });
  }

  protected format(item: InputItem): string {
    const text = item.value.toLocaleString('en-US', {
      minimumFractionDigits: item.decimals,
      maximumFractionDigits: item.decimals,
    });
    return item.unit ? `${text} ${item.unit}` : text;
  }

  protected percent(value: number): number {
    return Math.round(value * 1000) / 10;
  }

  protected stripX(position: number): number {
    return 10 + position * 980;
  }

  protected factorWidth(value: number): number {
    return Math.max(4, (Math.abs(value) / this.maxFactor()) * 100);
  }

  protected modelWidth(r2: number): number {
    return (r2 / this.bestR2()) * 100;
  }

  private loadProfile() {
    this.loading.set(true);
    this.http
      .get<Profile>(`${API_URL}/api/profile`, { params: { province: this.province(), year: this.year() } })
      .subscribe({
        next: (profile) => {
          this.inputs.set(profile.inputs);
          this.original.set(Object.fromEntries(profile.inputs.map((i) => [i.key, i.value])));
          this.predict();
        },
        error: () => this.offline(),
      });
  }

  private offline() {
    this.loading.set(false);
    this.connected.set(false);
    this.error.set(`The page cannot reach the back end at ${API_URL}. Start the back end, then press Try again.`);
  }
}
