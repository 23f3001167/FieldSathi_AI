"use client";
import { useState } from "react";
export default function Business() {
  const [v, set] = useState([
    50, 100, 499, 120, 500000, 6, 22, 8, 150, 10, 450, 4,
  ]);
  const [org, n, p, d, f, t, w, m, h, r, c, review] = v,
    workers = org * n,
    mrr = workers * p,
    gross = mrr - workers * d,
    hours = (n * t * w * m) / 60,
    cash = r * c,
    fee = n * p;
  const money = (a: number) =>
    "₹" + a.toLocaleString("en-IN", { maximumFractionDigits: 2 });
  return (
    <>
      <h2>What could a first visit save?</h2>
      <p>
        Illustrative monthly assumptions • no actual customers or guaranteed
        savings.
      </p>
      <div className="grid">
        <article>
          <h3>Business assumptions</h3>
          {[
            "Organisations",
            "Active workers per customer",
            "Monthly price / worker ₹",
            "Direct cost / worker ₹",
            "Fixed expenses ₹",
            "Tasks per worker / day",
            "Working days",
            "Minutes saved per task",
            "Worker cost / hour ₹",
            "Visits avoided per customer",
            "Travel only / visit ₹",
            "Review minutes saved per task",
          ].map((a, i) => (
            <label className="row" key={a}>
              {a}
              <input
                type="number"
                min="0"
                value={v[i]}
                onChange={(e) =>
                  set(
                    v.map((x, j) =>
                      i === j ? Math.max(0, +e.target.value) : x,
                    ),
                  )
                }
              />
            </label>
          ))}
        </article>
        <section>
          <article>
            <small>SUBSCRIPTION MODEL</small>
            <h2>{money(mrr)} MRR</h2>
            {Object.entries({
              "Paying workers": workers,
              ARR: money(12 * mrr),
              "Direct costs": money(d * workers),
              "Gross profit": money(gross),
              Margin: mrr ? ((100 * gross) / mrr).toFixed(2) + "%" : "—",
              "Operating profit before tax": money(gross - f),
              "Break-even workers":
                p > d ? Math.ceil(f / (p - d)) : "No break-even",
            }).map(([a, b]) => (
              <p className="row" key={a}>
                {a}
                <b>{b}</b>
              </p>
            ))}
            <p>
              Proposed • Starter ₹299 / Professional ₹699 / Enterprise custom
            </p>
          </article>
          <article>
            <h3>One customer</h3>
            <p>
              Freed capacity {hours.toFixed(1)} hours ({money(hours * h)}).
              Review capacity {((n * t * w * review) / 60).toFixed(1)} hours.
              Neither is counted as cash.
            </p>
            <p>
              Travel savings {money(cash)} less licence {money(fee)}.
            </p>
            <strong>
              Cash ROI{" "}
              {fee
                ? (((cash - fee) * 100) / fee).toFixed(1) + "%"
                : "undefined"}
            </strong>
          </article>
        </section>
      </div>
    </>
  );
}
