import { useState } from "react";

interface DottedNoteProps {
  term: string;
  note: string;
}

export function DottedNote({ term, note }: DottedNoteProps) {
  const [open, setOpen] = useState(false);

  return (
    <span className="dotted-wrap">
      <button
        type="button"
        className={`dotted-trigger ${open ? "is-open" : ""}`}
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
      >
        {term}
      </button>
      {open && <span className="dotted-drawer">{note}</span>}
    </span>
  );
}
