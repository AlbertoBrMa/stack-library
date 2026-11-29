/** Error de contenido que impide generar la web; el mensaje empieza por el archivo que hay que revisar. */
export class BuildError extends Error {
  constructor(file: string, problem: string, options?: ErrorOptions) {
    super(`${file}: ${problem}`, options);
    this.name = "BuildError";
  }
}
