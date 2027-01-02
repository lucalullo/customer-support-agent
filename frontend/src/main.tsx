import { useEffect, useState, useRef, useContext, type ReactNode } from "react";
import { createRoot } from "react-dom/client";
import {
  ArrowRight,
  BookOpen,
  ChartNoAxesCombined,
  CircleCheckBig,
  Inbox,
  LayoutDashboard,
  LogOut,
  Settings2,
  Languages,
  ArrowLeft,
  Menu,
  X,
  PanelLeftClose,
  LockKeyhole,
  Eye,
  EyeOff,
  ShieldCheck,
} from "lucide-react";
import {
  Auth,
  Lang,
  api,
  Brand,
  useAction,
  useLang,
  useName,
  fields,
  ApiError,
  Notice,
  useUser,
  type User,
  type FormEventData,
} from "./core";
import { InboxPage, Dashboard } from "./Inbox";
import { TicketPage } from "./Ticket";
import { Library, Settings } from "./Settings";
import "./workspace.css";
import "../demo/type.css";
import "./focus-app.css";

function Language({ switchLanguage }: { switchLanguage: () => void }) {
  const lang = useContext(Lang);
  return (
    <button
      className="lang"
      lang={lang === "it" ? "en" : "it"}
      title={lang === "it" ? "Switch to English" : "Passa a italiano"}
      onClick={switchLanguage}
    >
      <Languages />
      {lang === "it" ? "English" : "Italiano"}
    </button>
  );
}

function Login({
  setup,
  onUser,
  change,
}: {
  setup: boolean;
  onUser: (u: User) => void;
  change: () => void;
}) {
  const t = useLang(),
    action = useAction();
  const [show, showPass] = useState(false);
  const [created, done] = useState(false);
  const initial = setup && !created;
  const title = initial
    ? t("Crea il primo account", "Create the first account")
    : t("Accedi", "Sign in");
  function submit(event: FormEventData) {
    const { username, password, token } = fields(event);
    void action.act(async () => {
      if (initial) {
        await api("auth/setup", { username, password, token });
        done(true);
      }
      await api("auth/login", { username, password });
      try {
        onUser(await api<User>("auth/me"));
      } catch (error) {
        if (error instanceof ApiError && error.status === 401)
          throw new ApiError(428);
        throw error;
      }
    });
  }
  return (
    <div className="welcome">
      <a className="skip" href="#form">
        {t("Vai al modulo", "Skip to form")}
      </a>
      <div className="identity">
        <Brand />
        <div className="correspondence" aria-hidden="true">
          <i />
          <i />
          <i />
          <i />
          <i />
          <i />
          <i />
          <i />
          <i />
        </div>
        <div className="signoff">
          <ShieldCheck />
          {t("Ambiente locale", "Local workspace")}
        </div>
      </div>
      <main className="access">
        <div className="accessTop">
          <span className="demo">
            <Environment />
          </span>
          <Language switchLanguage={change} />
        </div>
        <form id="form" onSubmit={submit} data-enter>
          <h1>{title}</h1>
          <p>
            {initial
              ? t(
                  "Genera un codice monouso dal terminale del progetto. Scade dopo dieci minuti.",
                  "Generate a one-time code in the project terminal. It expires in ten minutes.",
                )
              : t(
                  "Usa il tuo account del team di assistenza.",
                  "Use your support team account.",
                )}
          </p>
          {initial && (
            <>
              <code>docker compose exec api python -m support.bootstrap</code>
              <label>
                {t("Codice monouso", "One-time code")}
                <input
                  name="token"
                  autoComplete="one-time-code"
                  type="password"
                  required
                  maxLength={100}
                />
              </label>
            </>
          )}
          <label>
            {t("Nome utente", "Username")}
            <input
              name="username"
              required
              autoComplete="username"
              pattern="[a-z0-9._\-]{3,48}"
              minLength={3}
              maxLength={48}
              autoCapitalize="none"
              spellCheck={false}
            />
          </label>
          <label>
            Password{" "}
            <span className="password">
              <input
                name="password"
                type={show ? "text" : "password"}
                required
                minLength={15}
                maxLength={128}
                autoComplete={initial ? "new-password" : "current-password"}
              />
              <button
                type="button"
                className="icon"
                aria-label={
                  show
                    ? t("Nascondi password", "Hide password")
                    : t("Mostra password", "Show password")
                }
                onClick={() => showPass(!show)}
              >
                {show ? <EyeOff /> : <Eye />}
              </button>
            </span>
          </label>
          {initial && (
            <small>
              {t(
                "Usa almeno 15 caratteri e una password dedicata alla demo.",
                "Use at least 15 characters and a password unique to this demo.",
              )}
            </small>
          )}
          <button disabled={action.busy} className="primary">
            {initial ? t("Crea amministratore", "Create administrator") : title}
            <ArrowRight />
          </button>
          {action.feedback}
        </form>
        <small className="foot">
          <LockKeyhole />
          {t(
            "Solo dati sintetici. Controlla la modalità prima di procedere.",
            "Synthetic data only. Check the mode before continuing.",
          )}
        </small>
      </main>
    </div>
  );
}

type Screen =
  "overview" | "tickets" | "review" | "articles" | "analytics" | "settings";
function Shell({ change, end }: { change: () => void; end: () => void }) {
  const t = useLang(),
    fmt = useName(),
    user = useUser(),
    logout = useAction();
  const admin = user.role === "admin";
  const [screen, navigate] = useState<Screen>(admin ? "settings" : "overview");
  const [ticket, open] = useState<number>();
  const [minimized, minimize] = useState(false);
  const [generation, reload] = useState(0);
  const target = useRef<HTMLElement>(null);
  const mobile = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const wide = window.matchMedia("(min-width: 781px)");
    const close = () => { if (wide.matches) mobile.current?.close(); };
    wide.addEventListener("change",close);
    return () => wide.removeEventListener("change",close);
  }, []);
  const menu = [
    {
      id: "overview",
      name: t("Panoramica", "Overview"),
      icon: LayoutDashboard,
    },
    { id: "tickets", name: t("Ticket", "Tickets"), icon: Inbox },
    { id: "review", name: t("Revisioni", "Reviews"), icon: CircleCheckBig },
    { id: "articles", name: t("Conoscenze", "Knowledge"), icon: BookOpen },
    {
      id: "analytics",
      name: t("Analisi", "Analytics"),
      icon: ChartNoAxesCombined,
    },
    { id: "settings", name: t("Impostazioni", "Settings"), icon: Settings2 },
  ] as const;
  const visible = menu.filter(
    (x) => !admin || x.id === "settings" || x.id === "articles",
  );
  const label = menu.find((x) => x.id === screen)!.name;
  function visit(page: Screen, id?: number) {
    navigate(page);
    open(id);
    reload((v) => v + 1);
  }
  useEffect(() => {
    target.current?.focus();
    window.scrollTo(0, 0);
  }, [screen, ticket]);
  const controls = {
    open: (id: number) => visit(screen === "review" ? "review" : "tickets", id),
    newCase: () => visit("tickets", 0),
  };
  const navigation = (
    <nav aria-label={t("Navigazione principale", "Main navigation")}>
          {visible.map(({ id, name, icon: Icon }) => (
            <button
              key={id}
              title={name}
              aria-label={name}
              aria-current={screen === id ? "page" : undefined}
              onClick={() => {
                mobile.current?.close();
                visit(id);
              }}
            >
              <Icon />
              <span>{name}</span>
            </button>
          ))}
        </nav>
  );
  let view: ReactNode;
  if (ticket !== undefined)
    view = (
      <TicketPage
        key={ticket}
        id={ticket}
        onOpen={controls.open}
        back={() => visit(screen)}
      />
    );
  else if (screen === "articles") view = <Library />;
  else if (screen === "settings") view = <Settings />;
  else if (screen === "analytics" || screen === "overview")
    view = (
      <Dashboard
        details={screen === "analytics"}
        {...controls}
        review={() => visit("review")}
        inbox={() => visit("tickets")}
      />
    );
  else
    view = <InboxPage key={screen} queue={screen === "review"} {...controls} />;
  return (
    <div className={"shell " + (minimized ? "smallNav" : "")}>
      <a className="skip" href="#main">
        {t("Vai al contenuto", "Skip to content")}
      </a>
      <aside className="rail">
        <Brand />
        {navigation}
        <div className="profile">
          <b className="initial">{user.username.slice(0, 2).toUpperCase()}</b>
          <div>
            {user.username}
            <small>{fmt(user.role)}</small>
          </div>
        </div>
      </aside>
      <dialog className="menuSheet" ref={mobile} aria-labelledby="menu-name" onClick={(event) => {
        if (event.target === event.currentTarget) mobile.current?.close();
      }}>
        <div>
          <div className="row">
            <h2 id="menu-name">{t("Menu", "Menu")}</h2>
            <button type="button" className="icon" aria-label={t("Chiudi menu","Close menu")} onClick={()=>mobile.current?.close()}><X /></button>
          </div>
          {navigation}
          <div className="user"><strong>{user.username}</strong><small>{fmt(user.role)}</small></div>
        </div>
      </dialog>
      <div className="workspace">
        <header className="top" aria-label={t("Area di lavoro","Workspace")}>
          <button type="button" className="icon openMenu" aria-label={t("Apri navigazione","Open navigation")} aria-haspopup="dialog" onClick={()=>mobile.current?.showModal()}>
            <Menu/>
          </button>
          <div className="row">
            <button
              aria-expanded={!minimized}
              className="icon collapse"
              aria-label={t("Ridimensiona menu", "Resize sidebar")}
              onClick={() => minimize(!minimized)}
            >
              <PanelLeftClose />
            </button>
            {ticket !== undefined ? (
              <button onClick={() => visit(screen)}>
                <ArrowLeft />
                {label}
              </button>
            ) : (
              <span className="current">{label}</span>
            )}
          </div>
          <div className="row topTools">
            <span className="demo">
              <Environment />
            </span>
            <Language switchLanguage={change} />
            <button
              className="icon"
              title={t("Esci", "Sign out")}
              aria-label={t("Esci", "Sign out")}
              onClick={() =>
                logout.act(
                  async () => {
                    await api("auth/logout", {});
                    end();
                  },
                  t("Terminare la sessione?", "Sign out?"),
                )
              }
            >
              <LogOut />
            </button>
          </div>
        </header>
        <main id="main" ref={target} tabIndex={-1} key={generation}>
          {logout.feedback}
          {view}
        </main>
      </div>
    </div>
  );
}

function Environment() {
  const [mode, setMode] = useState("loading");
  const lang = useContext(Lang);
  useEffect(() => {
    fetch("/health")
      .then((response) => response.json())
      .then((value) => setMode(value.mode))
      .catch(() => setMode("offline"));
  }, []);
  if (mode === "demo") return lang === "it" ? "Demo locale" : "Local demo";
  if (mode === "gmail") return lang === "it" ? "Prova Gmail" : "Gmail trial";
  if (mode === "gemini") return lang === "it" ? "Prova Gemini" : "Gemini trial";
  return mode === "loading" ? "…" : "Offline";
}

function App() {
  const [lang, setLang] = useState<"it" | "en">(() =>
    localStorage.getItem("language") === "en" ? "en" : "it",
  );
  const [user, setUser] = useState<User | null>(null);
  const [first, setup] = useState<boolean>();
  const [error, setError] = useState<unknown>();
  const [refresh, check] = useState(0);
  useEffect(() => {
    document.documentElement.lang = lang;
    localStorage.setItem("language", lang);
  }, [lang]);
  useEffect(() => {
    let live = true;
    function end() {
      setUser(null);
      setup(false);
    }
    window.addEventListener("session-ended", end);
    async function load() {
      try {
        const u = await api<User>("auth/me");
        if (live) setUser(u);
      } catch (error) {
        if (!(error instanceof ApiError) || error.status !== 401) throw error;
        const { required } = await api<{ required: boolean }>(
          "auth/enrollment",
        );
        if (live) setup(required);
      }
    }
    load().catch((e) => {
      if (live) setError(e);
    });
    return () => {
      live = false;
      window.removeEventListener("session-ended", end);
    };
  }, [refresh]);
  function change() {
    setLang(lang === "it" ? "en" : "it");
  }
  return (
    <Lang.Provider value={lang}>
      <Auth.Provider value={user}>
        {user ? (
          <Shell
            change={change}
            end={() => {
              setUser(null);
              setup(false);
            }}
          />
        ) : first !== undefined ? (
          <Login setup={first} change={change} onUser={setUser} />
        ) : (
          <Notice
            error={error}
            retry={() => {
              setError(undefined);
              check((x) => x + 1);
            }}
          />
        )}
      </Auth.Provider>
    </Lang.Provider>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
