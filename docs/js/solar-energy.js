// One-hour DC samples in watts, ten 365-day years. Limit each hour before averaging.
export const days = [31,28,31,30,31,30,31,31,30,31,30,31];
export const start = days.map((_, i) => days.slice(0, i).reduce((a, b) => a+b, 0) * 24);
const sum = (values) => values.reduce((a, b) => a+b, 0);

export function estimate(data, count, losses, limit) {
  const { dc } = data.layouts[count];
  const years = dc.length / 8760;
  const annual = new Float64Array(years), hourly = new Float64Array(8760);
  const clear = new Float64Array(8760);
  const factor = (1 - losses/100) / 1000;
  let beforeClip = 0;
  for (let i = 0; i < dc.length; i++) {
    const power = dc[i] * factor;
    const ac = limit ? Math.min(power, limit) : power;
    beforeClip += power;
    annual[Math.floor(i/8760)] += ac;
    hourly[i%8760] += ac / years;
    clear[i%8760] += data.open[i] * count * factor / years;
  }
  const monthly = start.map((s, m) => sum(hourly.subarray(s, s+days[m]*24)));
  return { hourly, clear, monthly, annual, mean: sum(monthly), clip: Math.max(0, beforeClip-sum(annual))/years,
    shade: 1 - beforeClip / (years * sum(clear)) };
}
