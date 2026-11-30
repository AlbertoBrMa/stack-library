import { afterEach, describe, expect, it, vi } from "vitest";
import { type BookData, mergeBookData, setRead } from "../src/lib/userdata";
import { type LocalStore, PUSH_DELAY_MS, type RemoteStore, SyncEngine, type SyncStatus } from "../src/scripts/sync/engine";

const empty = (): BookData => ({ progress: { read: [], last: null }, notes: {} });

// Una "nube" compartida por varios dispositivos, que reordena las claves al devolverlas como
// podría hacer Firestore.
class FakeCloud {
  docs = new Map<string, BookData>();
  writes = 0;
  private readonly listeners = new Set<(docs: Map<string, BookData>, initial: boolean) => void>();

  store(): RemoteStore {
    return {
      // Como la transacción de Firestore: combina con lo que haya en la nube antes de guardar.
      save: (bookId, incoming) => {
        this.writes += 1;
        const current = this.docs.get(bookId);
        const data = current ? mergeBookData(incoming, current) : incoming;
        this.docs.set(bookId, structuredClone(data));
        for (const listener of this.listeners) {
          queueMicrotask(() => {
            listener(new Map([[bookId, this.reordered(data)]]), false);
          });
        }
        return Promise.resolve();
      },
      // Como onSnapshot: la primera entrega trae todos los documentos.
      watch: (listener) => {
        this.listeners.add(listener);
        const all = new Map([...this.docs].map(([id, data]) => [id, this.reordered(data)]));
        queueMicrotask(() => {
          listener(all, true);
        });
        return () => this.listeners.delete(listener);
      },
    };
  }

  private reordered(data: BookData): BookData {
    const notes = Object.fromEntries(Object.entries(data.notes).reverse());
    return { notes, progress: { ...data.progress } };
  }
}

class FakeDevice implements LocalStore {
  data = new Map<string, BookData>();
  statuses: SyncStatus[] = [];
  private listener: ((bookId: string | null) => void) | null = null;

  books = (): string[] => [...this.data.keys()];
  load = (bookId: string): BookData => structuredClone(this.data.get(bookId) ?? empty());
  saveRemote = (bookId: string, data: BookData): void => {
    this.data.set(bookId, structuredClone(data));
  };
  onLocalChange = (listener: (bookId: string | null) => void): (() => void) => {
    this.listener = listener;
    return () => {
      this.listener = null;
    };
  };

  edit(bookId: string, change: (data: BookData) => BookData): void {
    this.data.set(bookId, change(this.load(bookId)));
    this.listener?.(bookId);
  }
}

async function settle(): Promise<void> {
  await vi.advanceTimersByTimeAsync(PUSH_DELAY_MS * 3);
}

afterEach(() => {
  vi.useRealTimers();
});

describe("sincronización: arranque", () => {
  it("al empezar combina lo de los dos lados y sube solo lo que falta", async () => {
    vi.useFakeTimers();
    const cloud = new FakeCloud();
    cloud.docs.set("python", { progress: { read: ["objects"], last: "objects", at: 10, changes: { objects: 10 } }, notes: {} });
    const pc = new FakeDevice();
    pc.data.set("python", { progress: setRead({ read: [], last: "execution", at: 5 }, "execution", true, 20), notes: { "execution/": { text: "ojo", at: 3 } } });
    const engine = new SyncEngine(pc, cloud.store(), (status) => pc.statuses.push(status));
    await engine.start();
    await settle();
    expect(pc.data.get("python")?.progress.read).toEqual(["execution", "objects"]);
    expect(cloud.docs.get("python")?.notes).toEqual({ "execution/": { text: "ojo", at: 3 } });
    expect(cloud.writes).toBe(1);
    expect(pc.statuses.at(-1)).toBe("synced");
    engine.stop();
  });
});

describe("sincronización: cambios en vivo", () => {
  it("lo que cambia en un dispositivo llega al otro, y no se reenvían en bucle", async () => {
    vi.useFakeTimers();
    const cloud = new FakeCloud();
    const pc = new FakeDevice();
    const movil = new FakeDevice();
    const engines = [new SyncEngine(pc, cloud.store(), () => undefined), new SyncEngine(movil, cloud.store(), () => undefined)];
    await Promise.all(engines.map((engine) => engine.start()));
    pc.edit("python", (data) => ({ ...data, notes: { "gil/locks": { text: "repasar", at: 100 }, "gil/": { text: "x", at: 100 } } }));
    await settle();
    expect(movil.data.get("python")?.notes["gil/locks"]?.text).toBe("repasar");
    movil.edit("python", (data) => ({ ...data, progress: setRead(data.progress, "gil", true, 200) }));
    await settle();
    expect(pc.data.get("python")?.progress.read).toEqual(["gil"]);
    const writes = cloud.writes;
    await settle();
    expect(cloud.writes).toBe(writes);
    for (const engine of engines) {
      engine.stop();
    }
  });

  it("agrupa varios cambios seguidos en una sola escritura y avisa de los errores", async () => {
    vi.useFakeTimers();
    const cloud = new FakeCloud();
    const pc = new FakeDevice();
    const engine = new SyncEngine(pc, cloud.store(), (status) => pc.statuses.push(status));
    await engine.start();
    for (const at of [1, 2, 3]) {
      pc.edit("js", (data) => ({ ...data, progress: setRead(data.progress, `c${String(at)}`, true, at) }));
    }
    await settle();
    expect(cloud.writes).toBe(1);
    pc.data.set("go", { progress: setRead({ read: [], last: null }, "intro", true, 9), notes: {} });
    const failing = { ...cloud.store(), save: () => Promise.reject(new Error("sin red")) };
    const errors = vi.spyOn(console, "error").mockImplementation(() => undefined);
    const broken = new SyncEngine(pc, failing, (status) => pc.statuses.push(status));
    await broken.start();
    expect(pc.statuses.at(-1)).toBe("error");
    expect(errors).toHaveBeenCalled();
    engine.stop();
    broken.stop();
  });
});

describe("sincronización: sin pisar a otros", () => {
  it("un cambio de otro dispositivo que aún no se había visto no se pierde al subir", async () => {
    vi.useFakeTimers();
    const cloud = new FakeCloud();
    const pc = new FakeDevice();
    const engine = new SyncEngine(pc, cloud.store(), () => undefined);
    await engine.start();
    // Otro dispositivo escribe directamente en la nube sin que el PC llegue a enterarse.
    cloud.docs.set("python", { progress: { read: [], last: null }, notes: { "memory/x": { text: "del móvil", at: 50 } } });
    pc.edit("python", (data) => ({ ...data, notes: { "execution/y": { text: "del pc", at: 60 } } }));
    await settle();
    expect(Object.keys(cloud.docs.get("python")?.notes ?? {}).sort()).toEqual(["execution/y", "memory/x"]);
    engine.stop();
    pc.edit("python", (data) => ({ ...data, notes: {} }));
    await settle();
    expect(cloud.docs.get("python")?.notes["execution/y"]?.text).toBe("del pc");
  });
});
