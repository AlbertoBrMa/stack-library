import type { Element, ElementContent, Root, RootContent } from "hast";
import { toString } from "hast-util-to-string";
import type { VFile } from "vfile";
import { CLASSES, IDS } from "../dom-names";
import { slugify, uniqueSlug } from "../text";

export interface SectionInfo {
  slug: string;
  title: string;
  text: string;
}

declare module "vfile" {
  interface DataMap {
    sections: SectionInfo[];
    introText: string;
  }
}

// Una sección no puede llamarse igual que un id fijo de la página: los anclajes y el JS irían a otro elemento.
const RESERVED_IDS = Object.values(IDS);

function element(tagName: string, properties: Element["properties"], children: ElementContent[]): Element {
  return { type: "element", tagName, properties, children };
}

function isH2(node: RootContent): node is Element {
  return node.type === "element" && node.tagName === "h2";
}

function asContent(nodes: RootContent[]): ElementContent[] {
  return nodes.filter((node): node is ElementContent => node.type !== "doctype");
}

function plainText(nodes: ElementContent[]): string {
  return nodes
    .map((node) => toString(node))
    .join(" ")
    .replace(/\s+/g, " ")
    .trim();
}

function buildSection(heading: Element, body: ElementContent[], slug: string, title: string): Element {
  const anchor = element("a", { className: [CLASSES.sectionAnchor], href: `#${slug}` }, heading.children);
  const button = element("button", { type: "button", className: [CLASSES.askButton] }, [
    { type: "text", value: "Preguntar" },
  ]);
  return element("section", { className: [CLASSES.section], id: slug, dataTitle: title }, [
    element("div", { className: [CLASSES.sectionHead] }, [element("h2", {}, [anchor]), button]),
    element("div", { className: [CLASSES.sectionBody] }, body),
  ]);
}

function splitByHeading(children: RootContent[]): { intro: RootContent[]; groups: [Element, RootContent[]][] } {
  const intro: RootContent[] = [];
  const groups: [Element, RootContent[]][] = [];
  for (const node of children) {
    const current = groups.at(-1);
    if (isH2(node)) {
      groups.push([node, []]);
    } else if (current) {
      current[1].push(node);
    } else {
      intro.push(node);
    }
  }
  return { intro, groups };
}

export function rehypeSections() {
  return (tree: Root, file: VFile): void => {
    const { intro, groups } = splitByHeading(tree.children);
    const used = new Set<string>(RESERVED_IDS);
    const sections: SectionInfo[] = [];
    const wrapped = groups.map(([heading, nodes]) => {
      const title = toString(heading).trim();
      const slug = uniqueSlug(slugify(title), used);
      const body = asContent(nodes);
      sections.push({ slug, title, text: plainText(body) });
      return buildSection(heading, body, slug, title);
    });
    const introContent = asContent(intro);
    file.data.sections = sections;
    file.data.introText = plainText(introContent);
    tree.children = [element("div", { className: [CLASSES.chapterIntro] }, introContent), ...wrapped];
  };
}
