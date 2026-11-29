function copySync(text: string): boolean {
  const area = document.createElement("textarea");
  area.value = text;
  area.setAttribute("readonly", "");
  area.style.position = "fixed";
  area.style.opacity = "0";
  // Con un <dialog> modal abierto el resto del documento es inerte: el textarea tiene que ir dentro.
  const host = document.activeElement?.closest("dialog") ?? document.body;
  host.append(area);
  area.select();
  try {
    // execCommand está obsoleto, pero es lo único que copia de forma síncrona en todos los navegadores.
    // eslint-disable-next-line @typescript-eslint/no-deprecated
    return document.execCommand("copy");
  } catch (error) {
    console.error("No se pudo copiar con execCommand", error);
    return false;
  } finally {
    area.remove();
  }
}

async function copyAsync(text: string): Promise<boolean> {
  if (!("clipboard" in navigator)) {
    return false;
  }
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch (error) {
    console.error("No se pudo copiar con navigator.clipboard", error);
    return false;
  }
}

/** Copia primero de forma síncrona (tiene que ocurrir dentro del clic) y resuelve si alguna vía funcionó. */
export async function copyText(text: string): Promise<boolean> {
  const copiedSync = copySync(text);
  const copiedAsync = await copyAsync(text);
  return copiedSync || copiedAsync;
}
