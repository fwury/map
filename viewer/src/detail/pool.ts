/** A small pool of detail-synthesis workers (see worker.ts). */
type Pending = { resolve: (v: any) => void; reject: (e: any) => void };

export class DetailPool {
  private workers: Worker[] = [];
  private pending = new Map<number, Pending>();
  private next = 0;
  private rr = 0;
  /** called with the river centrelines drawn in each detail tile */
  onTraces?: (level: number, x: number, y: number, tr: { rid: number; ll: Float32Array }[]) => void;

  constructor(dataBase: string, template: string, maxZ: number, radiusM: number, lakes?: string, water?: any, rivers?: any, veg?: any) {
    const n = Math.max(2, Math.min(6, (navigator.hardwareConcurrency || 4) - 1));
    const baseUrl = new URL(dataBase, location.href).href;
    for (let i = 0; i < n; i++) {
      const w = new Worker(new URL("./worker.ts", import.meta.url), { type: "module" });
      w.onmessage = (ev) => {
        const p = this.pending.get(ev.data.id);
        if (!p) return;
        this.pending.delete(ev.data.id);
        ev.data.error ? p.reject(new Error(ev.data.error)) : p.resolve(ev.data);
      };
      w.postMessage({ op: "init", baseUrl, template, maxZ, radiusM, lakes, water, rivers, veg });
      this.workers.push(w);
    }
  }

  private call(msg: any): Promise<any> {
    const id = this.next++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.workers[this.rr++ % this.workers.length].postMessage({ ...msg, id });
    });
  }

  /** Refined relief tile as a canvas (256x256). */
  async image(level: number, x: number, y: number): Promise<HTMLCanvasElement> {
    const { img, tr } = await this.call({ op: "image", level, x, y });
    if (tr && tr.length && this.onTraces) this.onTraces(level, x, y, tr);
    const c = document.createElement("canvas");
    c.width = 256; c.height = 256;
    c.getContext("2d")!.putImageData(new ImageData(img, 256, 256), 0, 0);
    return c;
  }

  /** Refined heights for a terrain tile (size x size, edges included). */
  async heights(level: number, x: number, y: number, size: number): Promise<Float32Array> {
    const { h } = await this.call({ op: "heights", level, x, y, size });
    return h;
  }
}
