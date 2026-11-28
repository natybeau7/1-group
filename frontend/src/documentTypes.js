export function libraryMessage(error) {
  const message = error?.message || String(error || "");
  if (message.includes("public.documents") || message.includes("PGRST205")) {
    return "The document library is not ready yet. Run the Supabase SQL setup, then refresh.";
  }
  return message;
}

export const DOCUMENT_TYPES = [
  {
    id: "Exams",
    title: "Exams",
    detail: "Exam schedules, rooms, times, and what students should bring.",
  },
  {
    id: "Calendar",
    title: "Calendar",
    detail: "Academic calendar, term dates, and university deadlines.",
  },
  {
    id: "Guidelines",
    title: "Guidelines",
    detail: "Registration guides and official student rules.",
  },
  {
    id: "Announcement",
    title: "Announcement",
    detail: "Official notices published for the campus.",
  },
];
