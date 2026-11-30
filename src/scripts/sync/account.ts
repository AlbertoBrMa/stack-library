import { ACCOUNT } from "../../lib/account-names";
import { readFirebaseConfig } from "../../lib/sync-config";
import { sameData } from "../../lib/userdata";
import { clearLocalData, loadBookData, loadSyncUid, onDataChange, saveNotes, saveProgress, saveSyncUid, storedBooks } from "../storage";
import { type LocalStore, SyncEngine, type SyncStatus } from "./engine";
import type { Cloud, SyncUser } from "./firebase";

interface AccountView {
  root: HTMLElement;
  label: HTMLElement;
  avatar: HTMLElement;
  who: HTMLElement;
  status: HTMLElement;
  help: HTMLElement;
  signIn: HTMLButtonElement;
  signOut: HTMLButtonElement;
}

const HELP_SIGNED_OUT = "Inicia sesión para guardar tu progreso y tus apuntes en tu cuenta y tenerlos en todos tus dispositivos.";
const HELP_SIGNED_IN = "Al cerrar sesión, tu progreso y tus apuntes se borran de este navegador, pero siguen en tu cuenta.";

const STATUS_TEXT: Record<SyncStatus, string> = {
  syncing: "Sincronizando…",
  synced: "Sincronizado",
  error: "No se ha podido sincronizar. Se reintentará con el próximo cambio.",
};

const localStore: LocalStore = {
  books: storedBooks,
  load: loadBookData,
  // Solo se escribe la parte que cambia, para no despertar sin motivo a las demás pestañas.
  saveRemote: (bookId, data) => {
    const current = loadBookData(bookId);
    if (!sameData({ ...current, notes: {} }, { ...data, notes: {} })) {
      saveProgress(bookId, data.progress, "remote");
    }
    if (!sameData({ ...current, progress: data.progress }, data)) {
      saveNotes(bookId, data.notes, "remote");
    }
  },
  onLocalChange: (listener) =>
    onDataChange((bookId, source) => {
      if (source === "local") {
        listener(bookId);
      }
    }),
};

function find<T extends Element>(root: Element, className: string, type: new () => T): T | null {
  const element = root.querySelector(`.${className}`);
  return element instanceof type ? element : null;
}

function readView(root: HTMLElement): AccountView | null {
  const parts = {
    label: find(root, ACCOUNT.label, HTMLElement),
    avatar: find(root, ACCOUNT.avatar, HTMLElement),
    who: find(root, ACCOUNT.who, HTMLElement),
    status: find(root, ACCOUNT.status, HTMLElement),
    help: find(root, ACCOUNT.help, HTMLElement),
    signIn: find(root, ACCOUNT.signIn, HTMLButtonElement),
    signOut: find(root, ACCOUNT.signOut, HTMLButtonElement),
  };
  const { label, avatar, who, status, help, signIn, signOut } = parts;
  return label && avatar && who && status && help && signIn && signOut ? { root, label, avatar, who, status, help, signIn, signOut } : null;
}

function showUser(view: AccountView, user: SyncUser | null): void {
  view.root.classList.toggle("is-signed-in", user !== null);
  view.label.textContent = user ? "Cuenta" : "Entrar";
  view.avatar.textContent = user ? (user.name || user.email).charAt(0).toUpperCase() || "☁" : "☁";
  view.who.hidden = user === null;
  view.who.textContent = user ? `${user.name}${user.email ? ` · ${user.email}` : ""}` : "";
  view.help.textContent = user ? HELP_SIGNED_IN : HELP_SIGNED_OUT;
  view.signIn.hidden = user !== null;
  view.signOut.hidden = user === null;
  if (!user) {
    view.root.dataset["status"] = "";
    view.status.textContent = "";
  }
}

function showStatus(view: AccountView, status: SyncStatus): void {
  view.root.dataset["status"] = status;
  view.status.textContent = STATUS_TEXT[status];
}

interface Session {
  engine: SyncEngine | null;
}

/**
 * Empieza a sincronizar con la cuenta `user`. Si este navegador se sincronizó antes con otra cuenta
 * (un ordenador compartido), sus datos se borran antes: no deben acabar en la cuenta nueva.
 */
function startSession(view: AccountView, cloud: Cloud, user: SyncUser, session: Session): void {
  const previous = loadSyncUid();
  if (previous !== null && previous !== user.uid) {
    clearLocalData();
  }
  saveSyncUid(user.uid);
  const engine = new SyncEngine(localStore, cloud.remote(user.uid), (status) => {
    showStatus(view, status);
  });
  session.engine = engine;
  void engine.start();
}

// Al cerrar sesión se sube lo pendiente y se borran los datos del navegador: siguen en la cuenta.
async function endSession(cloud: Cloud, session: Session): Promise<void> {
  const engine = session.engine;
  session.engine = null;
  await engine?.flush();
  engine?.stop();
  clearLocalData();
  saveSyncUid(null);
  await cloud.signOut();
}

function bindButtons(view: AccountView, cloud: Cloud, session: Session): void {
  view.signIn.addEventListener("click", () => {
    view.status.textContent = "";
    cloud.signIn().catch((error: unknown) => {
      console.error("No se ha podido iniciar sesión", error);
      view.status.textContent = "No se ha podido iniciar sesión. Si el navegador bloqueó la ventana, permítela y vuelve a probar.";
    });
  });
  view.signOut.addEventListener("click", () => {
    endSession(cloud, session).catch((error: unknown) => {
      console.error("No se ha podido cerrar la sesión", error);
      view.status.textContent = "No se ha podido cerrar la sesión. Vuelve a probar.";
    });
  });
}

function start(view: AccountView, cloud: Cloud): void {
  const session: Session = { engine: null };
  bindButtons(view, cloud, session);
  view.signIn.disabled = false;
  cloud.onUser((user) => {
    session.engine?.stop();
    session.engine = null;
    showUser(view, user);
    if (user) {
      startSession(view, cloud, user, session);
    }
  });
  // En el móvil, cambiar de app no siempre dispara pagehide: lo fiable es visibilitychange.
  const flush = (): void => {
    void session.engine?.flush();
  };
  window.addEventListener("pagehide", flush);
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "hidden") {
      flush();
    }
  });
}

/** Activa el botón de cuenta y la sincronización, si la web se generó con configuración de Firebase. */
export function initAccount(): void {
  const root = document.querySelector<HTMLElement>(`.${ACCOUNT.root}`);
  const config = readFirebaseConfig(root?.dataset["config"]);
  const view = root ? readView(root) : null;
  if (!view || !config) {
    return;
  }
  view.signIn.disabled = true;
  import("./firebase")
    .then(({ connect }) => {
      start(view, connect(config));
    })
    .catch((error: unknown) => {
      console.error("No se ha podido cargar la sincronización", error);
      view.status.textContent = "La sincronización no está disponible ahora mismo.";
    });
}
