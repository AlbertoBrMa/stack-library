// Todo lo que habla con Firebase. Se carga con import() solo si hay configuración, para que la web
// sin cuentas no descargue el SDK.
import { initializeApp } from "firebase/app";
import { type Auth, getAuth, GoogleAuthProvider, onAuthStateChanged, signInWithPopup, signOut } from "firebase/auth";
import { collection, doc, type DocumentData, type Firestore, getFirestore, onSnapshot, runTransaction, serverTimestamp } from "firebase/firestore";
import type { FirebaseConfig } from "../../lib/sync-config";
import { type BookData, mergeBookData, toNotes, toProgress } from "../../lib/userdata";
import { chapterAliases } from "../chapter-keys";
import type { RemoteStore } from "./engine";

export interface SyncUser {
  uid: string;
  name: string;
  email: string;
}

export interface Cloud {
  onUser: (listener: (user: SyncUser | null) => void) => void;
  /** Devuelve false si el lector cerró la ventana de inicio de sesión (no es un error). */
  signIn: () => Promise<boolean>;
  signOut: () => Promise<void>;
  remote: (uid: string) => RemoteStore;
}

/** Ruta de los datos: users/<uid>/books/<libro> (la misma que protegen las reglas de firestore.rules). */
const USERS = "users";
const BOOKS = "books";

function toBookData(bookId: string, data: DocumentData | undefined): BookData {
  const aliases = chapterAliases(bookId);
  return { progress: toProgress(data?.["progress"], aliases), notes: toNotes(data?.["notes"], aliases) };
}

async function popupSignIn(auth: Auth): Promise<boolean> {
  try {
    await signInWithPopup(auth, new GoogleAuthProvider());
    return true;
  } catch (error) {
    const code = (error as { code?: unknown }).code;
    if (code === "auth/popup-closed-by-user" || code === "auth/cancelled-popup-request") {
      return false;
    }
    throw error;
  }
}

function remoteStore(db: Firestore, uid: string): RemoteStore {
  const books = collection(db, USERS, uid, BOOKS);
  return {
    save: async (bookId, data) => {
      const ref = doc(books, bookId);
      await runTransaction(db, async (transaction) => {
        const current = await transaction.get(ref);
        const merged = current.exists() ? mergeBookData(data, toBookData(bookId, current.data())) : data;
        transaction.set(ref, { ...merged, updated: serverTimestamp() });
      });
    },
    watch: (listener, onError) => {
      let initial = true;
      return onSnapshot(
        books,
        (snapshot) => {
          // Sin conexión, la primera entrega puede venir de la caché vacía: se espera a la del servidor.
          if (initial && snapshot.metadata.fromCache) {
            return;
          }
          if (initial) {
            initial = false;
            listener(new Map(snapshot.docs.map((d) => [d.id, toBookData(d.id, d.data())])), true);
            return;
          }
          // Los cambios propios aún sin confirmar ya están aquí: no hace falta combinarlos.
          const changed = snapshot.docChanges().filter((change) => change.type !== "removed" && !change.doc.metadata.hasPendingWrites);
          if (changed.length > 0) {
            listener(new Map(changed.map((change) => [change.doc.id, toBookData(change.doc.id, change.doc.data())])), false);
          }
        },
        onError,
      );
    },
  };
}

export function connect(config: FirebaseConfig): Cloud {
  const app = initializeApp(config);
  const auth = getAuth(app);
  const db = getFirestore(app);
  return {
    onUser: (listener) => {
      onAuthStateChanged(auth, (user) => {
        listener(user ? { uid: user.uid, name: user.displayName ?? "", email: user.email ?? "" } : null);
      });
    },
    signIn: () => popupSignIn(auth),
    signOut: () => signOut(auth),
    remote: (uid) => remoteStore(db, uid),
  };
}
