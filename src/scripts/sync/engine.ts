import { type BookData, mergeBookData, sameData } from "../../lib/userdata";

/** Los datos de este navegador (localStorage), vistos por el sincronizador. */
export interface LocalStore {
  books: () => string[];
  load: (bookId: string) => BookData;
  /** Guarda datos que llegan de otro dispositivo (no deben volver a subirse por sí solos). */
  saveRemote: (bookId: string, data: BookData) => void;
  /**
   * Avisa de cambios hechos por el lector (null: no se sabe qué libro, por ejemplo al borrarlo
   * todo). Devuelve cómo dejar de escuchar.
   */
  onLocalChange: (listener: (bookId: string | null) => void) => () => void;
}

/** Los datos del usuario en la nube, un documento por libro. */
export interface RemoteStore {
  loadAll: () => Promise<Map<string, BookData>>;
  /**
   * Combina `data` con lo que haya en la nube en ese momento y guarda el resultado (en una
   * transacción): así nunca se pisa un cambio de otro dispositivo que aún no se había visto.
   */
  save: (bookId: string, data: BookData) => Promise<void>;
  /** Llama a `listener` con cada documento que cambia en la nube; devuelve cómo dejar de escuchar. */
  watch: (listener: (bookId: string, data: BookData) => void) => () => void;
}

export type SyncStatus = "syncing" | "synced" | "error";

export const PUSH_DELAY_MS = 1500;

function merge(local: BookData, remote: BookData | undefined): BookData {
  return remote ? mergeBookData(local, remote) : local;
}

/**
 * Mantiene iguales los datos de este navegador y los de la nube: al empezar combina todo, después
 * sube lo que cambia aquí (con un pequeño retraso para agrupar cambios) y baja lo que cambia en
 * otros dispositivos. Solo escribe cuando la combinación difiere de lo que ya hay, así que dos
 * dispositivos conectados a la vez no se responden en bucle.
 */
export class SyncEngine {
  private readonly known = new Map<string, BookData>();
  private readonly timers = new Map<string, ReturnType<typeof setTimeout>>();
  private readonly unsubscribers: (() => void)[] = [];
  private pending = 0;
  private failed = false;
  private stopped = false;

  constructor(
    private readonly local: LocalStore,
    private readonly remote: RemoteStore,
    private readonly onStatus: (status: SyncStatus) => void,
  ) {}

  async start(): Promise<void> {
    await this.track(async () => {
      const remote = await this.remote.loadAll();
      const books = new Set([...this.local.books(), ...remote.keys()]);
      await Promise.all([...books].map((bookId) => this.reconcile(bookId, remote.get(bookId))));
    });
    if (this.stopped) {
      return;
    }
    try {
      this.unsubscribers.push(
        this.remote.watch((bookId, data) => {
          void this.track(() => this.reconcile(bookId, data));
        }),
        this.local.onLocalChange((bookId) => {
          this.schedule(bookId);
        }),
      );
    } catch (error) {
      console.error("No se ha podido empezar a escuchar cambios", error);
      this.onStatus("error");
    }
  }

  stop(): void {
    this.stopped = true;
    for (const unsubscribe of this.unsubscribers.splice(0)) {
      unsubscribe();
    }
    for (const timer of this.timers.values()) {
      clearTimeout(timer);
    }
    this.timers.clear();
  }

  /** Sube ya lo que esté esperando (al salir de la página). */
  async flush(): Promise<void> {
    const books = [...this.timers.keys()];
    for (const timer of this.timers.values()) {
      clearTimeout(timer);
    }
    this.timers.clear();
    await Promise.all(books.map((bookId) => this.track(() => this.reconcile(bookId, this.known.get(bookId)))));
  }

  private schedule(bookId: string | null): void {
    for (const id of bookId === null ? this.local.books() : [bookId]) {
      clearTimeout(this.timers.get(id));
      this.timers.set(
        id,
        setTimeout(() => {
          this.timers.delete(id);
          void this.track(() => this.reconcile(id, this.known.get(id)));
        }, PUSH_DELAY_MS),
      );
    }
  }

  private async reconcile(bookId: string, remote: BookData | undefined): Promise<void> {
    if (this.stopped) {
      return;
    }
    if (remote) {
      this.known.set(bookId, remote);
    }
    const local = this.local.load(bookId);
    const merged = merge(local, remote);
    if (!sameData(merged, local)) {
      this.local.saveRemote(bookId, merged);
    }
    if (!remote || !sameData(merged, remote)) {
      this.known.set(bookId, merged);
      await this.remote.save(bookId, merged);
    }
  }

  private async track(work: () => Promise<void>): Promise<void> {
    this.pending += 1;
    this.onStatus("syncing");
    try {
      await work();
    } catch (error) {
      this.failed = true;
      console.error("Error al sincronizar", error);
    } finally {
      this.pending -= 1;
      if (this.pending === 0) {
        this.onStatus(this.failed ? "error" : "synced");
        this.failed = false;
      }
    }
  }
}
