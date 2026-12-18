"use client";
import { useState, useEffect, useRef } from "react";
import Dexie from "dexie";
import {
  Mic,
  Camera,
  ArrowRight,
  AudioLines,
  ShieldCheck,
  Square,
  LogOut,
  Volume2,
} from "lucide-react";
import Business from "./business";
type User = {
  id: string;
  name: string;
  role: string;
  organization: string;
  days: number;
  active: boolean;
};
type Step = {
  id: string;
  label: string;
  kind: string;
  value?: string;
  reason: string;
  evidence?: string;
  required: boolean;
  confirmed: boolean;
  confidence: string;
};
type Pack = {
  id: string;
  active: boolean;
  data: { title: string; description: string; version: number };
};
type EventRow = {
  id: string;
  actor: string;
  action: string;
  at: number;
  comment: string;
  field: string;
  text: string;
  method: string;
  value: string;
  confidence: string;
  digest: string;
  evidence: string;
  reason: string;
  duplicate: boolean;
  pages: { page: number; text: string }[];
};
type Visit = {
  id: string;
  title: string;
  status: string;
  worker: string;
  rev: number;
  fields: Record<string, Step>;
  next: string;
  pack: Pack["data"];
  conflicts: string[];
  pending: string[];
  complete: boolean;
  readiness: number;
  history: EventRow[];
  calculation: string;
  open: string[];
};
type Job = {
  client: string;
  owner: string;
  task: string;
  field: string;
  previous: string;
  lang: string;
  file: Blob;
};
const db = new Dexie("sathi-v1");
db.version(1).stores({
  sync: "client,owner",
  visits: "id,owner",
  profile: "id",
});
const base = "/api/v1";
let refreshing: Promise<Response> | undefined;
async function api(path: string, body?: unknown, retry = true): Promise<any> {
  const form = body instanceof FormData;
  const res = await fetch(base + path, {
    method: body ? "POST" : "GET",
    headers: {
      "X-Field": "1",
      ...(!form ? { "Content-Type": "application/json" } : {}),
    },
    body: form ? body : JSON.stringify(body),
  });
  if (res.status === 401 && retry && path != "/login") {
    refreshing ??= fetch(base + "/refresh", {
      method: "POST",
      headers: { "X-Field": "1" },
    }).finally(() => {
      refreshing = undefined;
    });
    if ((await refreshing).ok) return api(path, body, false);
  }
  if (!res.ok)
    throw Error(
      (await res.json().catch(() => ({}))).detail || "Server unavailable",
    );
  return res.json();
}
const phrases = {
  en: [
    "Retake the photograph",
    "Compare the serial numbers",
    "Confirm the reading",
    "Collect the missing evidence",
    "Ready for review",
    "Ask your supervisor",
  ],
  te: [
    "ఫోటో మళ్లీ తీయండి",
    "సీరియల్ నంబర్లు సరిచూడండి",
    "వివరాలు నిర్ధారించండి",
    "ఆధారాలు సేకరించండి",
    "సమీక్షకు సిద్ధం",
    "సూపర్వైజర్‌ని అడగండి",
  ],
  hi: [
    "फिर से फोटो लें",
    "सीरियल नंबर मिलाएँ",
    "जानकारी की पुष्टि करें",
    "छूटे हुए प्रमाण जोड़ें",
    "समीक्षा के लिए तैयार",
    "सुपरवाइज़र से पूछें",
  ],
};
type Lang = keyof typeof phrases;
export default function Home() {
  const [user, U] = useState<User>(),
    [tasks, T] = useState<Visit[]>([]),
    [task, V] = useState<Visit>(),
    [field, F] = useState(""),
    [tab, P] = useState("Visits"),
    [err, E] = useState(""),
    [busy, B] = useState(false),
    [offline, O] = useState(false),
    [queue, Q] = useState<Job[]>([]),
    [mode, M] = useState(""),
    [lang, L] = useState<Lang>("en"),
    [text, X] = useState(""),
    [comment, C] = useState(""),
    [packs, K] = useState<Pack[]>([]),
    [users, A] = useState<User[]>([]),
    [stats, S] = useState<Record<string, unknown>>({}),
    [keep, H] = useState(false);
  const mic = useRef<MediaRecorder | null>(null),
    working = useRef(false);
  const worker = user?.role === "worker",
    admin = user?.role === "admin",
    step = task?.fields[field],
    path = "/tasks/" + task?.id;
  const editable =
    worker && ["Active", "Returned", "Assigned"].includes(task?.status || "");
  async function run(fn: () => Promise<unknown>) {
    if (working.current) return;
    working.current = true;
    B(true);
    E("");
    try {
      await fn();
    } catch (e) {
      E((e as Error).message);
    } finally {
      working.current = false;
      B(false);
    }
  }
  async function refresh(u: User) {
    U(u);
    T(await api("/tasks?limit=100"));
    Q(await db.table("sync").where("owner").equals(u.id).toArray());
    if (u.role !== "worker") S(await api("/analytics"));
    if (u.role === "admin") {
      K(await api("/packs"));
      A(await api("/users"));
    }
  }
  async function remember(t: Visit, u = user) {
    V(t);
    T((old) => old.map((x) => (x.id === t.id ? t : x)));
    if (u && keep) await db.table("visits").put({ ...t, owner: u.id });
  }
  async function open(t: Visit) {
    let data = navigator.onLine
      ? await api("/tasks/" + t.id)
      : await db.table("visits").get(t.id);
    if (data?.status==="Assigned" && navigator.onLine && worker)
      data=await api("/tasks/"+t.id+"/actions",{action:"start",rev:data.rev});
    if (!data || (data.owner && data.owner !== user?.id))
      throw Error("Open this task online with offline storage enabled first.");
    await remember(data);
    F(data.conflicts[0] || data.pending[0] || Object.keys(data.fields)[0]);
    X("");
    C("");
  }
  async function boot() {
    O(!navigator.onLine);
    if (navigator.onLine) {
      const u = await api("/me").catch(() => null);
      if (u) {
        H(!!(await db.table("profile").get(u.id)));
        await refresh(u);
      }
    } else {
      const u = await db.table("profile").toCollection().first();
      if (u) {
        U(u);
        H(true);
        T(await db.table("visits").where("owner").equals(u.id).toArray());
        Q(await db.table("sync").where("owner").equals(u.id).toArray());
      }
    }
  }
  useEffect(() => {
    void run(boot);
    const on = () => O(false),
      off = () => O(true);
    window.addEventListener("online", on);
    window.addEventListener("offline", off);
    if ("serviceWorker" in navigator)
      void navigator.serviceWorker.register("/sw.js").then(async () => {
        const cache = await caches.open("field-shell-1");
        await Promise.allSettled(
          performance
            .getEntriesByType("resource")
            .filter((a) =>
              a.name.startsWith(location.origin + "/_next/static/"),
            )
            .map((a) => cache.add(a.name)),
        );
      });
    return () => {
      window.removeEventListener("online", on);
      window.removeEventListener("offline", off);
    };
  }, []);
  async function sync(jobs: Job[], force = false) {
    for (const job of jobs) {
      const url = "/tasks/" + job.task,
        form = new FormData();
      const previous = force
        ? (await api(url)).fields[job.field].evidence || ""
        : job.previous;
      Object.entries({ ...job, previous }).forEach(([k, v]) =>
        form.append(k, v),
      );
      M("Processing evidence…");
      try {
        const r = await api(url + "/evidence", form);
        await db.table("sync").delete(job.client);
        Q((old) => old.filter((x) => x.client !== job.client));
        if (task?.id === job.task) await remember(r);
        else {
          T((old) => old.map((t) => (t.id === r.id ? r : t)));
          if (keep) await db.table("visits").put({ ...r, owner: job.owner });
        }
        M("Synced");
        X("");
      } catch (e) {
        M("Needs attention");
        throw e;
      }
    }
  }
  useEffect(() => {
    if (!offline && queue.length && keep && !working.current)
      void run(() => sync(queue));
  }, [offline, keep]);
  async function capture(file: Blob) {
    if (!step || !user || !task || !file.size || file.size > 10000000)
      throw Error("Choose a nonempty file under 10 MB");
    if (offline && !keep)
      throw Error("Enable private-device storage before working offline.");
    const j = {
      client: crypto.randomUUID(),
      task: task.id,
      owner: user.id,
      field,
      lang,
      previous: step.evidence || "",
      file,
    };
    if (keep) {
      await db.table("sync").put(j);
      Q((old) => [...old, j]);
      M("Saved locally");
      X("");
    }
    if (!offline) await sync([j]);
  }
  async function action(action: string) {
    if (!task) return;
    const r = await api(path + "/actions", {
      action,
      field,
      rev: task.rev,
      comment,
    });
    await remember(r);
    C("");
    M("Saved");
    if (action === "confirm") F(r.pending[0] || field);
  }
  function record() {
    if (mic.current?.state === "recording") {
      mic.current.stop();
      return;
    }
    void run(async () => {
      window.speechSynthesis?.cancel();
      M("Listening…");
      if (!navigator.mediaDevices) {
        M("Unavailable");
        throw Error(
          "Microphone needs localhost or HTTPS. Upload a recording instead.",
        );
      }
      const stream = await navigator.mediaDevices
        .getUserMedia({ audio: true })
        .catch(() => {
          M("Unavailable");
        throw Error("Microphone unavailable. Upload or type instead.");
        });
      try {
        const rec = new MediaRecorder(stream);
        mic.current = rec;
        rec.ondataavailable = (e) => {
          stream.getTracks().forEach((x) => x.stop());
          M("Recorded");
          void run(() => capture(e.data));
        };
        rec.start();
        M("Recording");
        setTimeout(() => {
          if (rec.state === "recording") rec.stop();
        }, 45000);
      } catch (e) {
        stream.getTracks().forEach((t) => t.stop());
        M("Unavailable");
        throw e;
      }
    });
  }
  const prompt =
    phrases[lang][
      task?.open.length
        ? 5
        : task?.complete
          ? 4
          : task?.conflicts.length
            ? 1
            : step?.reason.startsWith("Confirm")
              ? 2
              : step?.kind === "image"
                ? 0
                : 3
    ];
  function speak() {
    const ss = window.speechSynthesis;
    const voice = ss
      ?.getVoices()
      .find((v) => v.lang.startsWith(lang) && v.localService);
    if (!voice) {
      M("No local voice. Use the written prompt.");
      return;
    }
    ss.cancel();
    const a = new SpeechSynthesisUtterance(
      prompt + (lang === "en" ? ". " + task?.next : ""),
    );
    a.voice = voice;
    a.onend = () => M("Awaiting confirmation");
    a.onerror = () => M("Voice unavailable");
    M("Speaking");
    ss.speak(a);
  }
  const recording = mode === "Recording";
  const alert = (
    <>
      {busy && <progress aria-label="Working" />}
      {err && (
        <p className="error" role="alert">
          {err}
        </p>
      )}
    </>
  );
  if (!user)
    return (
      <main className="landing">
        <div>
          <small>SYNERGYY / FIELD OPERATIONS</small>
          <h1>
            FieldSathi <em>AI</em>
          </h1>
          <h2>Speak. Capture. Verify. Report.</h2>
          <p>
            Find a missing photo or conflicting serial while you’re still on
            site. Share a traceable record with your reviewer.
          </p>
          <p>
            01 &nbsp; Guided capture　 02 &nbsp; EvidenceGraph　 03 &nbsp;
            Expert review
          </p>
        </div>
        <article>
          <h2>Sign in</h2>
          <p>Use your assigned organisation account.</p>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const data = Object.fromEntries(new FormData(e.currentTarget));
              void run(async () => refresh(await api("/login", data)));
            }}
          >
            <label>
              Account
              <input required name="name" autoComplete="username" />
            </label>
            <label>
              Password
              <input
                required
                type="password"
                name="password"
                autoComplete="current-password"
              />
            </label>
            <button disabled={busy}>
              Open workspace <ArrowRight />
            </button>
          </form>
          {alert}
        </article>
      </main>
    );
  return (
    <>
      <header className="app-header">
        <strong className="brand">
          FieldSathi <em>AI</em>
        </strong>
        <span className="user-meta">
          {user.organization} / {user.name}
        </span>
        <span className={"status-pill " + (offline ? "is-offline" : "is-online")}>
          {offline ? "Offline" : "Online"} • {queue.length} pending
        </span>
        <button
          disabled={offline || busy || recording}
          onClick={() =>
            run(async () => {
              if (queue.length)
                throw Error("Sync or remove pending items first");
              await api("/logout", {});
              await Promise.all(db.tables.map((t) => t.clear()));
              location.reload();
            })
          }
        >
          <LogOut size={16} /> Sign out
        </button>
      </header>
      <main className="app-main">
        <nav className="app-nav">
          {[
            "Visits",
            ...(!worker ? ["Operations", "Business"] : []),
            ...(admin ? ["Manage"] : []),
          ].map((label) => (
            <button
              key={label}
              disabled={recording || busy}
              className={tab === label ? "active" : "ghost"}
              onClick={() =>
                run(async () => {
                  P(label);
                  V(undefined);
                  M("");
                  if (!offline) await refresh(user);
                })
              }
            >
              {label}
            </button>
          ))}
        </nav>
        {alert}
        {worker && (
          <label>
            <input
              type="checkbox"
              checked={keep}
              disabled={!!queue.length || recording}
              onChange={(e) => {
                const yes = e.target.checked;
                void run(async () => {
                  await db.table("profile").clear();
                  await db.table("visits").clear();
                  if (yes) {
                    await db.table("profile").put(user);
                    if (task)
                      await db.table("visits").put({ ...task, owner: user.id });
                  }
                  H(yes);
                });
              }}
            />{" "}
            Private device only • store opened tasks locally for offline use. AI
            checks run after sync.
          </label>
        )}
        {queue.map((j) => (
          <p key={j.client}>
            Pending • {j.field}{" "}
            <button
              disabled={offline || busy}
              onClick={() => run(() => sync([j]))}
            >
              Retry sync
            </button>{" "}
            <button
              disabled={offline || busy}
              onClick={() => {
                if (
                  confirm(
                    "Compare the current field first. Replace it and preserve its history?",
                  )
                )
                  void run(() => sync([j], true));
              }}
            >
              Replace after review
            </button>{" "}
            <button
              onClick={() =>
                run(async () => {
                  if (confirm("Discard this local item?")) {
                    await db.table("sync").delete(j.client);
                    Q(queue.filter((q) => q !== j));
                  }
                })
              }
            >
              Discard
            </button>
          </p>
        ))}
        {tab === "Visits" && !task && (
          <>
            <h1 className="page-title">{worker ? "Your assignments" : "Review queue"}</h1>
            <p>
              Documentation readiness only. Always refer technical decisions to
              a qualified person.
            </p>
            {!tasks.length && (
              <article>
                No visits yet. Ask an administrator to assign one.
              </article>
            )}
            {[...tasks]
              .sort(
                (a, b) =>
                  b.open.length - a.open.length ||
                  b.conflicts.length - a.conflicts.length,
              )
              .map((t) => (
                <article key={t.id} className="row visit-row">
                  <section>
                    <small>
                      {t.status} / {t.conflicts.length} conflicting fields
                    </small>
                    <h2>{t.title}</h2>
                    <p>{t.next}</p>
                  </section>
                  <section>
                    <h2>{t.readiness}%</h2>
                    <button onClick={() => run(() => open(t))}>
                      Open visit <ArrowRight />
                    </button>
                  </section>
                </article>
              ))}
          </>
        )}
        {tab === "Visits" && task && (
          <>
            <h2>{task.title}</h2>
            <p>
              {task.pack.title} • v{task.pack.version} • {task.pack.description}
            </p>
            <div className="banner">
              <div>
                <small>
                  {task.status} / {task.readiness}% documentation readiness
                </small>
                <progress value={task.readiness} max={100} />
                <h3>{task.next}</h3>
                {task.open.length > 0 && <b>Expert review required</b>}
              </div>
              <ShieldCheck size={51} />
            </div>
            <div className="grid">
              <section>
                <article>
                  <small>CHECKLIST / {task.worker}</small>
                  {Object.values(task.fields).map((f) => (
                    <button
                      key={f.id}
                      disabled={busy || recording}
                      onClick={() => {
                        F(f.id);
                        X("");
                        M("");
                      }}
                      className={"field " + (field === f.id ? "selected" : "")}
                    >
                      <span>
                        {f.label}
                        {!f.required ? " (optional)" : ""}
                        <br />
                        <b>{f.value}</b>
                      </span>
                      <span className={f.reason ? "warn" : "good"}>
                        {task.conflicts.includes(f.id)
                          ? "Conflict"
                          : f.reason.split(" ")[0] || "Checked"}
                      </span>
                    </button>
                  ))}
                  <p>{task.calculation}</p>
                </article>
                <article>
                  <h3>Review record</h3>
                  <p>
                    Original files are hashed to detect file changes. This
                    cannot establish authenticity or safety.
                  </p>
                  <a href={base + path + "/report.pdf"}>PDF dossier</a> ·{" "}
                  <a href={base + path + "/report.json"} target="_blank">
                    JSON
                  </a>
                  {!admin && task.status !== "Accepted" && (
                    <>
                      <textarea
                        placeholder="Comment or reason for escalation"
                        value={comment}
                        onChange={(e) => C(e.target.value)}
                      />
                      {(worker
                        ? editable
                          ? ["submit", "escalate"]
                          : []
                        : [
                            "comment",
                            "return",
                            ...(task.open.length ? ["resolve"] : []),
                            ...(task.status === "Submitted" ? ["accept"] : []),
                          ]
                      ).map((a) => (
                        <button
                          key={a}
                          disabled={
                            busy ||
                            recording ||
                            offline ||
                            !!queue.length ||
                            (a === "submit" && !task.complete)
                          }
                          onClick={() => run(() => action(a))}
                        >
                          {
                            (
                              {
                                submit: "Submit for review",
                                escalate: "Ask expert",
                                comment: "Add comment",
                                return: "Request clarification",
                                resolve: "Record guidance & return",
                                accept: "Accept documentation",
                              } as Record<string, string>
                            )[a]
                          }
                        </button>
                      ))}
                    </>
                  )}
                </article>
              </section>
              <section>
                {step && editable && (
                  <article>
                    <small>CAPTURE / {mode || "Ready"}</small>
                    <h2>{step.label}</h2>
                    <p>{step.reason}</p>
                    {step.kind === "note" && (
                      <p>
                        Speech is experimental. Check every digit. If unclear,
                        type the exact label or enter it below.
                      </p>
                    )}
                    <select
                      aria-label="Speech language"
                      value={lang}
                      disabled={recording}
                      onChange={(e) => L(e.target.value as Lang)}
                    >
                      <option value="en">English</option>
                      <option value="te">Telugu + English</option>
                      <option value="hi">Hindi + English</option>
                    </select>
                    <p>{prompt}</p>
                    <button
                      className="ghost"
                      disabled={recording}
                      onClick={speak}
                    >
                      <Volume2 /> Read prompt
                    </button>
                    {step.kind === "note" && (
                      <button
                        className="record"
                        onClick={record}
                        disabled={busy}
                      >
                        {recording ? (
                          <>
                            <Square />
                            Stop
                          </>
                        ) : (
                          <>
                            <Mic />
                            Record
                          </>
                        )}
                      </button>
                    )}
                    {["note", "text"].includes(step.kind) && (
                      <>
                        {step.kind === "note" && step.id === "equipment" && (
                          <details>
                            <summary>
                              {
                                {
                                  te: "అక్షరాలు, అంకెలు నమోదు చేయండి",
                                  hi: "अक्षर और अंक दर्ज करें",
                                  en: "Enter serial one character at a time",
                                }[lang]
                              }
                            </summary>
                            <select
                              aria-label="Append a letter"
                              value=""
                              onChange={(e) => X(text + e.target.value)}
                            >
                              <option value="">Choose letter</option>
                              {"ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                                .split("")
                                .map((ch) => (
                                  <option key={ch}>{ch}</option>
                                ))}
                            </select>
                            {"0123456789".split("").map((n, i) => (
                              <button key={n} onClick={() => X(text + n)}>
                                {n}{" "}
                                {lang === "te"
                                  ? "౦౧౨౩౪౫౬౭౮౯"[i]
                                  : lang === "hi"
                                    ? "०१२३४५६७८९"[i]
                                    : ""}
                              </button>
                            ))}
                            <button onClick={() => X(text.slice(0, -1))}>
                              Undo
                            </button>
                          </details>
                        )}
                        <textarea
                          placeholder="Enter observation"
                          value={text}
                          onChange={(e) => X(e.target.value)}
                        />
                        <button
                          disabled={!text.trim() || recording || busy}
                          onClick={() =>
                            run(() =>
                              capture(new Blob([text], { type: "text/plain" })),
                            )
                          }
                        >
                          Save observation
                        </button>
                      </>
                    )}
                    {step.kind !== "text" && (
                      <label className="upload">
                        {step.kind === "note" ? <AudioLines /> : <Camera />}{" "}
                        {step.kind === "image"
                          ? "Take or choose photo"
                          : "Upload " + step.kind}
                        <input
                          type="file"
                          disabled={busy || recording}
                          accept={
                            step.kind === "note"
                              ? "audio/*"
                              : step.kind === "image"
                                ? "image/*"
                                : ".txt,.docx,.pdf,image/*"
                          }
                          onChange={(e) => {
                            const f = e.target.files?.[0];
                            if (f) void run(() => capture(f));
                            e.target.value = "";
                          }}
                        />
                      </label>
                    )}
                    {step.reason.startsWith("Confirm") && (
                      <button
                        disabled={offline || busy || recording}
                        onClick={() => run(() => action("confirm"))}
                      >
                        Confirm {step.value}
                      </button>
                    )}
                  </article>
                )}
                <article>
                  <h2>EvidenceGraph</h2>
                  <p>
                    Choose a checklist field to inspect its sources.
                    Replacements keep earlier versions.
                  </p>
                  {task.history
                    .filter(
                      (e) =>
                        e.field === field || task.conflicts.includes(e.field),
                    )
                    .map((e) => (
                      <div className="node" key={e.id}>
                        <small>
                          {e.field} → {e.method || e.action}
                        </small>
                        <h3>{e.value || "No clear value"}</h3>
                        <p>
                          {e.text} {e.reason}
                        </p>
                        {e.evidence && (
                          <a href={base + path + "/files/" + e.evidence}>
                            Open original
                          </a>
                        )}{" "}
                        {e.duplicate ? "Possible duplicate" : ""}
                        <p>
                          {e.method && "Confidence: " + e.confidence}{" "}
                          {e.pages?.map((x) => "p." + x.page).join(", ")}
                        </p>
                      </div>
                    ))}
                  {!step?.evidence && <p>No evidence linked yet.</p>}
                </article>
                <article>
                  <h3>Visit timeline</h3>
                  {task.history
                    .slice()
                    .reverse()
                    .map((e) => (
                      <p key={e.id}>
                        <small>
                          {new Date(e.at * 1000).toLocaleString()} • {e.actor}
                        </small>
                        <br />
                        {e.action} {e.field} {e.value} {e.comment}
                      </p>
                    ))}
                </article>
              </section>
            </div>
          </>
        )}
        {tab === "Operations" && (
          <>
            <h2>Recorded activity</h2>
            <p>
              Local estimates require a configured hourly rate. All inference
              stays local.
            </p>
            <div className="metrics">
              {Object.entries(stats).map(([a, b]) => (
                <article key={a}>
                  <small>{a}</small>
                  <h3>
                    {b === null
                      ? "No data"
                      : typeof b === "object"
                        ? Object.entries(b)
                            .map(([k, v]) => k + " · " + v)
                            .join(" / ") || "None"
                        : String(b)}
                  </h3>
                </article>
              ))}
            </div>
            {admin && <a href={base + "/export.csv"}>Export visits CSV</a>}
          </>
        )}
        {tab === "Business" && <Business />}
        {tab === "Manage" && admin && (
          <div className="grid">
            <section>
              <article>
                <h2>Assign visit</h2>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    const data = Object.fromEntries(
                      new FormData(e.currentTarget),
                    );
                    void run(async () => {
                      await api("/tasks", data);
                      await refresh(user);
                      P("Visits");
                    });
                  }}
                >
                  <input required name="title" placeholder="Visit title" />
                  {["worker", "supervisor"].map((role) => (
                    <label key={role}>
                      {role}
                      <select required name={role}>
                        {users
                          .filter((u) => u.active && u.role === role)
                          .map((u) => (
                            <option key={u.id} value={u.id}>
                              {u.name}
                            </option>
                          ))}
                      </select>
                    </label>
                  ))}
                  <select name="pack" required>
                    {packs
                      .filter((p) => p.active)
                      .map((p) => (
                        <option key={p.id} value={p.id}>
                          {p.data.title} v{p.data.version}
                        </option>
                      ))}
                  </select>
                  <button>Assign</button>
                </form>
              </article>
              <article>
                <h3>Team access</h3>
                {users.map((u) => (
                  <p key={u.id}>
                    {u.name} • {u.role}{" "}
                    {u.id !== user.id && (
                      <button
                        onClick={() =>
                          run(async () => {
                            await api("/users/" + u.id + "/toggle", {});
                            await refresh(user);
                          })
                        }
                      >
                        {u.active ? "Disable" : "Enable"}
                      </button>
                    )}
                  </p>
                ))}
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    const form = e.currentTarget;
                    const data = Object.fromEntries(new FormData(form));
                    void run(async () => {
                      await api("/users", data);
                      form.reset();
                      await refresh(user);
                    });
                  }}
                >
                  <input name="name" required placeholder="New account" />
                  <input
                    type="password"
                    required
                    minLength={12}
                    name="password"
                    placeholder="12+ characters"
                  />
                  <select name="role">
                    <option>worker</option>
                    <option>supervisor</option>
                    <option>admin</option>
                  </select>
                  <button>Create user</button>
                </form>
              </article>
            </section>
            <section>
              <article>
                <h2>Task packs</h2>
                {packs.map((p) => (
                  <details key={p.id}>
                    <summary>
                      {p.data.title} v{p.data.version} /{" "}
                      {p.active ? "Active" : "Draft"}
                    </summary>
                    <pre>{JSON.stringify(p.data, null, 2)}</pre>
                    {!p.active && (
                      <button
                        onClick={() =>
                          run(async () => {
                            if (confirm("Activate this version?"))
                              await api("/packs/" + p.id + "/activate", {});
                            await refresh(user);
                          })
                        }
                      >
                        Activate
                      </button>
                    )}
                  </details>
                ))}
                <label>
                  Import JSON draft
                  <input
                    type="file"
                    accept=".json"
                    onChange={(e) => {
                      const f = e.target.files?.[0];
                      if (f)
                        void run(async () => {
                          await api("/packs", JSON.parse(await f.text()));
                          await refresh(user);
                        });
                    }}
                  />
                </label>
              </article>
              <article>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    const days = new FormData(e.currentTarget).get("days");
                    void run(async () => {
                      await api("/retention/" + days, {});
                      U(await api("/me"));
                    });
                  }}
                >
                  <label>
                    Keep accepted originals for {user.days} days
                    <input
                      name="days"
                      type="number"
                      min={1}
                      max={3650}
                      defaultValue={user.days}
                    />
                  </label>
                  <button>Save policy</button>
                </form>
              </article>
            </section>
          </div>
        )}
      </main>
    </>
  );
}
