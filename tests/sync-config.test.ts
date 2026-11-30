import { describe, expect, it, vi } from "vitest";
import { parseFirebaseConfig, readFirebaseConfig } from "../src/lib/sync-config";

const VALID = { apiKey: "k", authDomain: "x.firebaseapp.com", projectId: "x", appId: "1:2:web:3", storageBucket: "ignorado" };

describe("configuración de Firebase", () => {
  it("sin variable no hay cuentas, y con ella se queda con los campos necesarios", () => {
    expect(parseFirebaseConfig(undefined)).toBeNull();
    expect(parseFirebaseConfig("  ")).toBeNull();
    expect(parseFirebaseConfig(JSON.stringify(VALID))).toEqual({ apiKey: "k", authDomain: "x.firebaseapp.com", projectId: "x", appId: "1:2:web:3" });
  });

  it("en el build, una configuración rota falla diciendo qué falta", () => {
    expect(() => parseFirebaseConfig("{")).toThrow("no es un JSON válido");
    expect(() => parseFirebaseConfig(JSON.stringify({ apiKey: "k" }))).toThrow("authDomain, projectId, appId");
  });

  it("en el navegador, una configuración rota desactiva la sincronización sin romper la página", () => {
    const errors = vi.spyOn(console, "error").mockImplementation(() => undefined);
    expect(readFirebaseConfig("[]")).toBeNull();
    expect(errors).toHaveBeenCalledOnce();
    errors.mockRestore();
  });
});
