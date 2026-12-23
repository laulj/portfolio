import {
  AreaSeries, ColorType, createChart, LineSeries, LineStyle, LineType, type IChartApi, type ISeriesApi, type UTCTimestamp,
} from 'lightweight-charts';
import { useEffect, useRef, useState } from 'react';
import type { Point } from '../api.ts';
import { day, money } from '../format.ts';

type Drawn = { chart: IChartApi; worth: ISeriesApi<'Area'>; paid: ISeriesApi<'Line'> };

const color = (name: string) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();

const local = (time: unknown, options: Intl.DateTimeFormatOptions) =>
  new Date(Number(time) * 1000).toLocaleString('en-GB', options);

function paint({ chart, worth, paid }: Drawn) {
  chart.applyOptions({
    layout: { background: { type: ColorType.Solid, color: 'transparent' }, textColor: color('--quiet') },
    grid: { vertLines: { visible: false }, horzLines: { color: color('--line') } },
  });
  worth.applyOptions({ lineColor: color('--accent'), topColor: color('--accent-wash'), bottomColor: 'transparent' });
  paid.applyOptions({ color: color('--ink') });
}

/** Net worth over time, with a stepped line for what had been paid by then. */
export function WorthChart({ points }: { points: Point[] }) {
  const container = useRef<HTMLDivElement>(null);
  const drawn = useRef<Drawn>(null);
  const latest = useRef(points);
  const [pointed, setPointed] = useState<Point | null>(null);

  useEffect(() => {
    const chart = createChart(container.current!, {
      autoSize: true,
      layout: { fontFamily: 'Figtree Variable, sans-serif' },
      rightPriceScale: { borderVisible: false },
      timeScale: {
        borderVisible: false,
        timeVisible: true,
        // Room for years of points on a phone
        minBarSpacing: 0.001,
        // The library writes UTC on its own; people read their own time
        tickMarkFormatter: (time: unknown, kind: number) =>
          local(time, kind < 1 ? { year: 'numeric' } : kind < 2 ? { month: 'short' }
            : kind < 3 ? { day: 'numeric', month: 'short' } : { hour: '2-digit', minute: '2-digit' }),
      },
      localization: {
        priceFormatter: money,
        timeFormatter: (time: unknown) => local(time, { dateStyle: 'medium', timeStyle: 'short' }),
      },
      // Leave the finger and the wheel to the page
      handleScroll: { mouseWheel: false, vertTouchDrag: false },
      handleScale: { mouseWheel: false },
    });
    const worth = chart.addSeries(AreaSeries, { lineWidth: 2, priceLineVisible: false });
    const paid = chart.addSeries(LineSeries, {
      lineWidth: 1,
      lineType: LineType.WithSteps,
      lineStyle: LineStyle.Dashed,
      priceLineVisible: false,
      lastValueVisible: false,
      crosshairMarkerVisible: false,
    });
    drawn.current = { chart, worth, paid };
    paint(drawn.current);

    chart.subscribeCrosshairMove(({ time }) =>
      setPointed(time === undefined ? null : (latest.current.find((point) => point.time === time) ?? null)),
    );
    const scheme = matchMedia('(prefers-color-scheme: dark)');
    const repaint = () => drawn.current && paint(drawn.current);
    scheme.addEventListener('change', repaint);
    return () => {
      scheme.removeEventListener('change', repaint);
      drawn.current = null;
      chart.remove();
    };
  }, []);

  useEffect(() => {
    const first = latest.current === points || latest.current[0]?.time !== points[0]?.time;
    latest.current = points;
    const series = (key: 'value' | 'cost') =>
      points.map((point) => ({ time: point.time as UTCTimestamp, value: point[key] }));
    drawn.current?.worth.setData(series('value'));
    drawn.current?.paid.setData(series('cost'));
    // Keep the zoom the reader chose when only the newest point changed
    if (first) drawn.current?.chart.timeScale().fitContent();
  }, [points]);

  const shown = pointed ?? points.at(-1);
  return (
    <figure className="worth-chart">
      <figcaption>
        <span className="key">Worth {shown && money(shown.value)}</span>
        <span className="key paid">Paid {shown && money(shown.cost)}</span>
        <span className="when">{pointed ? day(new Date(pointed.time * 1000)) : 'Now'}</span>
      </figcaption>
      <div ref={container} className="canvas" data-points={points.length} />
    </figure>
  );
}
