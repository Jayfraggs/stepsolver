import type { KeyEvaluation } from "../capabilities/gating";
import type { KeyDef, KeypadPageId } from "../keypad/types";

export const SUPPORTED_LOCALES = ["en", "es", "fr", "de", "ar"] as const;
export type SupportedLocale = (typeof SUPPORTED_LOCALES)[number];

export interface LocalizedPageCopy {
  readonly short: string;
  readonly spoken: string;
}

export interface LocaleCopy {
  readonly locale: SupportedLocale;
  readonly dir: "ltr" | "rtl";
  readonly decimalSeparator: "." | ",";
  readonly stubUnavailable: string;
  readonly alternatesSuffix: string;
  readonly pageSelectedAnnouncement: string;
  readonly pages: Readonly<Record<KeypadPageId, LocalizedPageCopy>>;
  readonly ui: {
    readonly keypadPagesLabel: string;
    readonly keypadToggle: string;
    readonly solve: string;
    readonly answer: string;
    readonly preview: string;
    readonly stepByStep: string;
    readonly showAllSteps: string;
    readonly nextStep: string;
    readonly retry: string;
    readonly searchHistory: string;
    readonly localeLabel: string;
    readonly handednessLabel: string;
    readonly handednessDefault: string;
    readonly handednessLeft: string;
    readonly handednessRight: string;
  };
  readonly keySpeechLabels: Readonly<Record<string, string>>;
}

const COMMA_LOCALES = new Set<SupportedLocale>(["es", "fr", "de"]);
const P_SHORT = { basic: "123", functions: "f(x)", trig: "sin", calculus: "∫ dx" } as const;

type LocalePack = readonly [
  SupportedLocale,
  "ltr" | "rtl",
  "." | ",",
  string,
  string,
  string,
  readonly [string, string, string, string],
  string,
  Readonly<Record<string, string>>,
];

const PACKS: readonly LocalePack[] = [
  [
    "en", "ltr", ".", "not available yet", "Hold for alternate keys", "selected",
    ["Basic keypad page", "Functions keypad page", "Trigonometry keypad page", "Calculus keypad page"],
    "Keypad pages|Keypad|Solve|Answer|Preview|Step-by-step|Show all steps|Next step|Retry|Search solved problems|Language|Layout|Standard|Left|Right",
    {},
  ],
  [
    "es", "ltr", ",", "no disponible todavía", "Mantén pulsado para alternativos", "seleccionada",
    ["Página teclado básico", "Página de funciones", "Página de trigonometría", "Página de cálculo"],
    "Páginas del teclado|Teclado|Resolver|Respuesta|Vista previa|Paso a paso|Mostrar todos|Siguiente paso|Reintentar|Buscar historial|Idioma|Diseño|Estándar|Zurdo|Diestro",
    { decimal: "coma decimal", fraction: "fracción", sqrt: "raíz cuadrada", backspace: "borrar" },
  ],
  [
    "fr", "ltr", ",", "pas encore disponible", "Maintenir pour variantes", "sélectionnée",
    ["Clavier de base", "Clavier fonctions", "Clavier trigonométrie", "Clavier calcul"],
    "Pages du clavier|Clavier|Résoudre|Réponse|Aperçu|Étape par étape|Tout afficher|Étape suivante|Réessayer|Rechercher l'historique|Langue|Disposition|Standard|Gaucher|Droitier",
    { decimal: "virgule décimale", fraction: "fraction", sqrt: "racine carrée", backspace: "effacer" },
  ],
  [
    "de", "ltr", ",", "noch nicht verfügbar", "Gedrückt halten", "ausgewählt",
    ["Basis-Tastatur", "Funktions-Tastatur", "Trigonometrie-Tastatur", "Analysis-Tastatur"],
    "Tastaturseiten|Tastatur|Lösen|Antwort|Vorschau|Schritt für Schritt|Alle zeigen|Nächster Schritt|Erneut|Verlauf durchsuchen|Sprache|Layout|Standard|Links|Rechts",
    { decimal: "Dezimalkomma", fraction: "Bruch", sqrt: "Quadratwurzel", backspace: "Löschen" },
  ],
  [
    "ar", "rtl", ".", "غير متاح بعد", "اضغط مطولا للبدائل", "محدد",
    ["المفاتيح الأساسية", "الدوال", "حساب المثلثات", "التفاضل والتكامل"],
    "صفحات لوحة المفاتيح|لوحة المفاتيح|حل|الإجابة|معاينة|خطوة بخطوة|عرض الكل|التالي|إعادة المحاولة|بحث السجل|اللغة|التخطيط|افتراضي|يسار|يمين",
    { decimal: "فاصلة عشرية", fraction: "كسر", sqrt: "جذر تربيعي", backspace: "حذف" },
  ],
];

const LOCALE_TABLE = Object.fromEntries(
  PACKS.map(([loc, dir, sep, stub, alt, sel, pg, uStr, keys]) => {
    const u = uStr.split("|");
    return [
      loc,
      {
        locale: loc,
        dir,
        decimalSeparator: sep,
        stubUnavailable: stub,
        alternatesSuffix: alt,
        pageSelectedAnnouncement: sel,
        pages: {
          basic: { short: P_SHORT.basic, spoken: pg[0] },
          functions: { short: P_SHORT.functions, spoken: pg[1] },
          trig: { short: P_SHORT.trig, spoken: pg[2] },
          calculus: { short: P_SHORT.calculus, spoken: pg[3] },
        },
        ui: {
          keypadPagesLabel: u[0] ?? "", keypadToggle: u[1] ?? "", solve: u[2] ?? "", answer: u[3] ?? "",
          preview: u[4] ?? "", stepByStep: u[5] ?? "", showAllSteps: u[6] ?? "", nextStep: u[7] ?? "",
          retry: u[8] ?? "", searchHistory: u[9] ?? "", localeLabel: u[10] ?? "", handednessLabel: u[11] ?? "",
          handednessDefault: u[12] ?? "", handednessLeft: u[13] ?? "", handednessRight: u[14] ?? "",
        },
        keySpeechLabels: keys,
      } satisfies LocaleCopy,
    ];
  }),
) as unknown as Readonly<Record<SupportedLocale, LocaleCopy>>;

export function normalizeLocale(input: string | null | undefined): SupportedLocale {
  if (!input) return "en";
  const base = input.toLowerCase().split(/[-_]/)[0] ?? "en";
  return (SUPPORTED_LOCALES as readonly string[]).includes(base) ? (base as SupportedLocale) : "en";
}

export function isRtlLocale(locale: SupportedLocale): boolean {
  return locale === "ar";
}

export function getDecimalSeparator(locale: SupportedLocale): "." | "," {
  return COMMA_LOCALES.has(locale) ? "," : ".";
}

export function getLocaleCopy(locale: SupportedLocale): LocaleCopy {
  return LOCALE_TABLE[locale];
}

export function formatLocalizedNumberDisplay(text: string, locale: SupportedLocale): string {
  const sep = getDecimalSeparator(locale);
  return sep === "." ? text : text.replace(/(^|[^\d])(\d+)\.(\d+)/g, `$1$2${sep}$3`);
}

export function getLocalizedKeyDisplayText(keyDef: KeyDef, locale: SupportedLocale): string {
  return keyDef.id === "decimal" ? getDecimalSeparator(locale) : keyDef.label.text;
}

export function getKeySpeechLabel(keyDef: KeyDef, locale: SupportedLocale = "en"): string {
  return getLocaleCopy(locale).keySpeechLabels[keyDef.id] ?? keyDef.a11yLabel;
}

export function formatKeyAccessibilityLabel(
  keyDef: KeyDef,
  evaluation: KeyEvaluation,
  locale: SupportedLocale = "en",
): string {
  const copy = getLocaleCopy(locale);
  const base = getKeySpeechLabel(keyDef, locale);
  if (evaluation.isStub) return `${base}, ${copy.stubUnavailable}`;
  if ((keyDef.longPress?.length ?? 0) > 0) return `${base}, ${copy.alternatesSuffix}`;
  return base;
}
