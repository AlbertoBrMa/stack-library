// Borradores de apuntes aún sin guardar, en sessionStorage: sobreviven a cambiar de capítulo y
// volver (en la misma pestaña), pero no se quedan en el navegador al cerrarla ni se sincronizan.
const PREFIX = "stack-library:draft:";

const draftKey = (bookId: string, key: string): string => `${PREFIX}${bookId}:${key}`;

export function loadDraft(bookId: string, key: string): string | null {
  try {
    return sessionStorage.getItem(draftKey(bookId, key));
  } catch (error) {
    console.error("No se pudo leer el borrador del apunte", error);
    return null;
  }
}

export function saveDraft(bookId: string, key: string, text: string): void {
  try {
    sessionStorage.setItem(draftKey(bookId, key), text);
  } catch (error) {
    console.error("No se pudo guardar el borrador del apunte", error);
  }
}

export function clearDraft(bookId: string, key: string): void {
  try {
    sessionStorage.removeItem(draftKey(bookId, key));
  } catch (error) {
    console.error("No se pudo borrar el borrador del apunte", error);
  }
}
