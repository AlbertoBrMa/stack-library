// Configuración de Firebase para sincronizar el progreso y los apuntes entre dispositivos. Llega en
// tiempo de build por la variable PUBLIC_FIREBASE_CONFIG (el JSON que da la consola de Firebase
// al registrar una app web). No es secreta: la protegen las reglas de Firestore (firestore.rules).
// Sin ella, la web funciona igual pero sin cuentas: todo se queda en el navegador.

export interface FirebaseConfig {
  apiKey: string;
  authDomain: string;
  projectId: string;
  appId: string;
}

const REQUIRED = ["apiKey", "authDomain", "projectId", "appId"] as const;

export function parseFirebaseConfig(raw: string | undefined): FirebaseConfig | null {
  if (raw === undefined || raw.trim() === "") {
    return null;
  }
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch (error) {
    throw new Error("PUBLIC_FIREBASE_CONFIG no es un JSON válido", { cause: error });
  }
  if (typeof parsed !== "object" || parsed === null) {
    throw new Error("PUBLIC_FIREBASE_CONFIG tiene que ser un objeto JSON");
  }
  const record = parsed as Record<string, unknown>;
  const missing = REQUIRED.filter((key) => typeof record[key] !== "string" || record[key] === "");
  if (missing.length > 0) {
    throw new Error(`A PUBLIC_FIREBASE_CONFIG le faltan campos: ${missing.join(", ")}`);
  }
  const field = (key: (typeof REQUIRED)[number]): string => String(record[key]);
  return { apiKey: field("apiKey"), authDomain: field("authDomain"), projectId: field("projectId"), appId: field("appId") };
}

/** Frase para el pie de las páginas: dónde se guardan los datos del lector. */
export function storageSentence(config: FirebaseConfig | null): string {
  return config
    ? "Se guarda en este navegador y, si inicias sesión, en tu cuenta, para tenerlo en todos tus dispositivos."
    : "Se guarda solo en este navegador.";
}

/** Para el navegador: no lanza, porque una configuración rota no debe romper la lectura. */
export function readFirebaseConfig(raw: string | undefined): FirebaseConfig | null {
  try {
    return parseFirebaseConfig(raw);
  } catch (error) {
    console.error("Configuración de Firebase no válida: la sincronización queda desactivada", error);
    return null;
  }
}
