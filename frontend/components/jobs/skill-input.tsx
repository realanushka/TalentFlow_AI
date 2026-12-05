"use client";

import { useState, type KeyboardEvent } from "react";

import { Input } from "@/components/ui/input";

// Same limits as the API (schemas/job.py): longer names or more skills are rejected there.
export const MAX_SKILL_LENGTH = 100;
export const MAX_SKILLS = 50;

/**
 * Tag-style input: type a skill and press Enter or comma. Backspace removes the last one.
 * Pasted lists ("Python, SQL; Docker" or one per line) become separate skills.
 */
export function SkillInput({
  id,
  value,
  onChange,
  placeholder,
}: {
  id: string;
  value: string[];
  onChange: (skills: string[]) => void;
  placeholder?: string;
}) {
  const [draft, setDraft] = useState("");
  const [problem, setProblem] = useState<string | null>(null);

  function add(raw: string) {
    const next = [...value];
    let issue: string | null = null;
    for (const part of raw.split(/[,;\n]/)) {
      const skill = part.trim().replace(/\s+/g, " ");
      if (!skill) continue;
      if (skill.length > MAX_SKILL_LENGTH) {
        issue = `"${skill.slice(0, 30)}…" is too long: keep each skill under ${MAX_SKILL_LENGTH} characters (e.g. "Python", not a sentence).`;
        continue;
      }
      if (next.some((s) => s.toLowerCase() === skill.toLowerCase())) continue;
      if (next.length >= MAX_SKILLS) {
        issue = `At most ${MAX_SKILLS} skills per list.`;
        break;
      }
      next.push(skill);
    }
    if (next.length !== value.length) onChange(next);
    setProblem(issue);
    setDraft("");
  }

  function onKeyDown(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === "Enter" || e.key === ",") {
      e.preventDefault();
      add(draft);
    } else if (e.key === "Backspace" && !draft && value.length) {
      onChange(value.slice(0, -1));
    }
  }

  return (
    <div className="flex flex-col gap-2">
      {value.length > 0 && (
        <ul className="flex flex-wrap gap-1.5" aria-label="Selected skills">
          {value.map((skill) => (
            <li key={skill} className="flex items-center gap-1 rounded-full bg-muted px-2.5 py-0.5 text-sm">
              {skill}
              <button
                type="button"
                onClick={() => onChange(value.filter((s) => s !== skill))}
                className="text-muted-foreground hover:text-foreground"
                aria-label={`Remove ${skill}`}
              >
                ×
              </button>
            </li>
          ))}
        </ul>
      )}
      <Input
        id={id}
        value={draft}
        onChange={(e) => setDraft(e.target.value)}
        onKeyDown={onKeyDown}
        onPaste={(e) => {
          const text = e.clipboardData.getData("text");
          if (/[,;\n]/.test(text)) {
            e.preventDefault();
            add(draft + text);
          }
        }}
        aria-invalid={problem ? true : undefined}
        aria-describedby={problem ? `${id}-problem` : undefined}
        onBlur={() => add(draft)}
        placeholder={placeholder ?? "Type a skill and press Enter"}
      />
      {problem && (
        <p id={`${id}-problem`} role="alert" className="text-xs text-destructive">
          {problem}
        </p>
      )}
    </div>
  );
}
