"use client";

import { useRef, useState } from "react";
import { Input } from "@/components/ui";
import { uploadFile } from "@/lib/upload";
import { toApiError } from "@/lib/api";
import { useToast } from "@/components/toast";
import type { TemplateField } from "@/lib/types";

type Props = {
  orgId: string;
  inspectionId: string;
  field: TemplateField;
  value: unknown;
  disabled?: boolean;
  onChange: (value: unknown) => void;
};

export function FieldControl({ orgId, inspectionId, field, value, disabled, onChange }: Props) {
  const [uploading, setUploading] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const toast = useToast();

  switch (field.type) {
    case "boolean":
      return (
        <label className="flex items-center gap-2">
          <input type="checkbox" checked={value === true} disabled={disabled} onChange={(e) => onChange(e.target.checked)} />
          <span className="text-sm text-gray-600">Yes</span>
        </label>
      );
    case "pass_fail":
    case "select":
      return (
        <select
          value={typeof value === "string" ? value : ""}
          disabled={disabled}
          onChange={(e) => onChange(e.target.value)}
          className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm"
        >
          <option value="">Select…</option>
          {(field.type === "pass_fail" ? ["Pass", "Fail"] : field.options ?? []).map((o) => (
            <option key={o} value={o}>{o}</option>
          ))}
        </select>
      );
    case "number":
    case "measurement":
      return (
        <div className="flex items-center gap-2">
          <Input
            type="number"
            inputMode="decimal"
            value={typeof value === "number" ? value : ""}
            disabled={disabled}
            onChange={(e) => onChange(e.target.value === "" ? null : Number(e.target.value))}
          />
          {field.unit && <span className="text-sm text-gray-500">{field.unit}</span>}
        </div>
      );
    case "long_text":
      return (
        <textarea
          value={typeof value === "string" ? value : ""}
          disabled={disabled}
          onChange={(e) => onChange(e.target.value)}
          rows={3}
          className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm"
        />
      );
    case "date":
      return (
        <Input type="date" value={typeof value === "string" ? value : ""} disabled={disabled} onChange={(e) => onChange(e.target.value)} />
      );
    case "photo": {
      const ids = Array.isArray(value) ? (value as string[]) : [];
      return (
        <div>
          <div className="mb-2 text-sm text-gray-500">{ids.length} photo(s) attached</div>
          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            capture="environment"
            className="hidden"
            onChange={async (e) => {
              const file = e.target.files?.[0];
              if (!file) return;
              setUploading(true);
              try {
                const asset = await uploadFile(orgId, file, inspectionId);
                onChange([...ids, asset.id]);
              } catch (err) {
                const msg = err instanceof Error && !("isAxiosError" in err) ? err.message : toApiError(err).detail;
                toast.notify(msg || "Upload failed. Please try another photo.", "error");
              } finally {
                setUploading(false);
                if (fileRef.current) fileRef.current.value = "";
              }
            }}
          />
          <button
            type="button"
            disabled={disabled || uploading}
            onClick={() => fileRef.current?.click()}
            className="rounded-md border border-dashed border-gray-300 px-4 py-3 text-sm text-gray-600"
          >
            {uploading ? "Uploading…" : "📷 Add photo"}
          </button>
        </div>
      );
    }
    default:
      return (
        <Input value={typeof value === "string" ? value : ""} disabled={disabled} onChange={(e) => onChange(e.target.value)} />
      );
  }
}
