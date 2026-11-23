import {
  Activity, AlertTriangle, ArrowRight, ArrowUpRight, Bell, Bold, BookOpen,
  Check, ClipboardCheck, Clock, Copy, Download, Eye, FileEdit, FilePlus2,
  FileText, GitBranch, Heading1, Heading2, Home, Italic, LayoutGrid,
  List, ListChecks, ListOrdered, Lock, LogOut, Menu, Moon, Palette,
  PanelLeftClose, PanelLeftOpen, Plus, Search, Sparkles, Sun, Target, Trash2,
  Users, X, createLucideIcon, type LucideIcon,
} from "lucide-react";

// O lucide-react 1.x não traz mais ícones de marca.
const Github = createLucideIcon("github", [
  ["path", { d: "M9 19c-4 1.5-4-2-6-2.5m12 5v-3.5a3 3 0 0 0-1-2.5c3 0 6-1.5 6-6.5a5 5 0 0 0-1.4-3.5 4.6 4.6 0 0 0-.1-3.5s-1.1-.3-3.5 1.3a12 12 0 0 0-6 0C6.6 1.2 5.5 1.5 5.5 1.5a4.6 4.6 0 0 0-.1 3.5A5 5 0 0 0 4 8.5c0 5 3 6.5 6 6.5a3 3 0 0 0-1 2.5V21", key: "github" }],
]);

export type IconName =
  | "home" | "people" | "plus" | "target" | "assessment" | "grid"
  | "collapse" | "expand" | "menu" | "close" | "bell" | "sun" | "moon"
  | "logout" | "github" | "book" | "lock" | "tree"
  | "palette" | "check" | "clock" | "sparkles" | "activity"
  | "arrow-right" | "arrow-up-right" | "file-text" | "file-plus" | "edit"
  | "eye" | "trash" | "search" | "download" | "copy"
  | "bold" | "italic" | "h1" | "h2" | "list" | "list-ordered" | "checklist" | "alert";

const ICONS: Record<IconName, LucideIcon> = {
  home: Home,
  people: Users,
  plus: Plus,
  target: Target,
  assessment: ClipboardCheck,
  grid: LayoutGrid,
  collapse: PanelLeftClose,
  expand: PanelLeftOpen,
  menu: Menu,
  close: X,
  bell: Bell,
  sun: Sun,
  moon: Moon,
  logout: LogOut,
  github: Github,
  book: BookOpen,
  lock: Lock,
  tree: GitBranch,
  palette: Palette,
  check: Check,
  clock: Clock,
  sparkles: Sparkles,
  activity: Activity,
  "arrow-right": ArrowRight,
  "arrow-up-right": ArrowUpRight,
  "file-text": FileText,
  "file-plus": FilePlus2,
  edit: FileEdit,
  eye: Eye,
  trash: Trash2,
  search: Search,
  download: Download,
  copy: Copy,
  bold: Bold,
  italic: Italic,
  h1: Heading1,
  h2: Heading2,
  list: List,
  "list-ordered": ListOrdered,
  checklist: ListChecks,
  alert: AlertTriangle,
};

export function Icon({ name, size = 20, className }: { name: IconName; size?: number; className?: string }) {
  const Component = ICONS[name];
  return <Component size={size} strokeWidth={1.85} className={className} aria-hidden="true" />;
}
