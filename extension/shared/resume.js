const MAX_PDF_BYTES = 8 * 1024 * 1024;

export function safeFilename(name) {
  const base = String(name || "resume.pdf").replace(/[^a-zA-Z0-9 ._-]/g, "_").slice(0, 120);
  return base.toLowerCase().endsWith(".pdf") ? base : base + ".pdf";
}

export async function pdfBytes(blob) {
  if (blob.size > MAX_PDF_BYTES) throw new Error("Use a PDF of 8 MB or less.");
  const bytes = new Uint8Array(await blob.arrayBuffer());
  if (new TextDecoder().decode(bytes.subarray(0, 5)) !== "%PDF-") {
    throw new Error("The selected data isn't a PDF.");
  }
  return bytes;
}

export function toBase64(bytes) {
  const chunks = [];
  for (let offset = 0; offset < bytes.length; offset += 16384) {
    chunks.push(String.fromCharCode(...bytes.subarray(offset, offset + 16384)));
  }
  return btoa(chunks.join(""));
}

export function downloadPdf(bytes, filename) {
  const link = document.createElement("a");
  const url = URL.createObjectURL(new Blob([bytes], { type: "application/pdf" }));
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 30000);
}
