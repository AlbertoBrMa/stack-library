export const IDS = {
  bookRoot: "book-root",
  content: "content",
  sidebar: "sidebar",
  menuButton: "menu-btn",
  drawerOverlay: "drawer-overlay",
  searchInput: "search-input",
  searchResults: "search-results",
  readCounter: "read-counter",
  readCheck: "read-check",
  continueButton: "continue-btn",
  askDialog: "ask-dialog",
  askHeading: "ask-heading",
  askContext: "ask-context",
  askSelection: "ask-selection",
  askSelectionBox: "ask-selection-box",
  askQuestion: "ask-question",
  toast: "toast",
} as const;

export const CLASSES = {
  section: "sec",
  sectionHead: "sec-head",
  sectionBody: "sec-body",
  sectionAnchor: "sec-anchor",
  chapterIntro: "chapter-intro",
  askButton: "ask-btn",
  copyButton: "copy-btn",
  tocLink: "toc-link",
  tocTitle: "toc-title",
} as const;

export const SELECTORS = {
  section: `section.${CLASSES.section}`,
  sectionBody: `.${CLASSES.sectionBody}`,
  askButton: `.${CLASSES.askButton}`,
  copyButton: `.${CLASSES.copyButton}`,
  tocLink: `.${CLASSES.tocLink}`,
  tocTitle: `.${CLASSES.tocTitle}`,
} as const;
