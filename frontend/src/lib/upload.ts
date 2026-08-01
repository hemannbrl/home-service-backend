import axios from "axios";
import { endpoints } from "./endpoints";
import type { MediaAsset } from "./types";

// Some browsers report an empty file.type (e.g. certain camera/HEIC captures), or
// one the API doesn't accept. Infer a supported MIME type from the extension.
const EXT_TO_MIME: Record<string, string> = {
  jpg: "image/jpeg", jpeg: "image/jpeg", png: "image/png",
  webp: "image/webp", heic: "image/heic", heif: "image/heic", pdf: "application/pdf",
};
const ALLOWED = new Set(Object.values(EXT_TO_MIME));

function resolveContentType(file: File): string {
  if (file.type && ALLOWED.has(file.type)) return file.type;
  const ext = file.name.split(".").pop()?.toLowerCase() ?? "";
  return EXT_TO_MIME[ext] ?? file.type ?? "";
}

/**
 * Full media upload flow: request a signed URL, upload the file directly to object
 * storage (bypassing the API), then tell the backend to process it. Returns the
 * asset once processing has been kicked off.
 */
export async function uploadFile(
  orgId: string,
  file: File,
  inspectionId: string,
): Promise<MediaAsset> {
  const contentType = resolveContentType(file);
  if (!ALLOWED.has(contentType)) {
    throw new Error("Unsupported file type. Please use a JPG, PNG, WEBP, HEIC, or PDF.");
  }
  const { asset, upload } = await endpoints.requestUpload(orgId, {
    filename: file.name,
    content_type: contentType,
    size_bytes: file.size,
    inspection: inspectionId,
  });

  // Upload straight to storage using a bare client (no app cookies/CSRF).
  await axios.request({
    url: upload.url,
    method: upload.method as "PUT",
    data: file,
    headers: upload.headers,
  });

  return endpoints.completeUpload(orgId, asset.id);
}
