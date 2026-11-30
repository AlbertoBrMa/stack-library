// Todo lo que habla con Firebase. Se carga con import() solo si hay configuración, para que la web
// sin cuentas no descargue el SDK.
import { initializeApp } from "firebase/app";
import { type Auth, getAuth, GoogleAuthProvider, onAuthStateChanged, signInWithPopup, signOut } from "firebase/auth";
import { collection, doc, type DocumentData, type Firestore, getDocs, getFirestore, onSnapshot, runTransaction, serverTimestamp } from "firebase/firestore";
import type { FirebaseConfig } from "../../lib/sync-config";
import { type BookData, mergeBookData, toNotes, toProgress } from "../../lib/userdata";
import { legacyChapters } from "../chapter-keys";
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
  const legacy = legacyChapters(bookId);
  return { progress: toProgress(data?.["progress"], legacy), notes: toNotes(data?.["notes"], legacy) };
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
    loadAll: async () => {
      const snapshot = await getDocs(books);
      return new Map(snapshot.docs.map((d) => [d.id, toBookData(d.id, d.data())]));
    },
    save: async (bookId, data) => {
      const ref = doc(books, bookId);
      await runTransaction(db, async (transaction) => {
        const current = await transaction.get(ref);
        const merged = current.exists() ? mergeBookData(data, toBookData(bookId, current.data())) : data;
        transaction.set(ref, { ...merged, updated: serverTimestamp() });
      });
    },
    watch: (listener) =>
      onSnapshot(
        books,
        (snapshot) => {
          for (const change of snapshot.docChanges()) {
            // Los cambios propios aún sin confirmar ya están aquí: no hace falta combinarlos.
            if (change.type !== "removed" && !change.doc.metadata.hasPendingWrites) {
              listener(change.doc.id, toBookData(change.doc.id, change.doc.data()));
            }
          }
        },
        (error) => {
          console.error("Se ha cortado la escucha de cambios de la nube", error);
        },
      ),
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
