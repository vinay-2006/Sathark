import { toast } from "sonner";

type Row = Record<string, string | number>;

function saveBlob(name: string, blob: Blob) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export function downloadCsv(name: string, rows: Row[]) {
  if (rows.length === 0) { toast.error("Nothing to export for the current filters."); return; }
  const headers = Object.keys(rows[0]!);
  const esc = (v: string | number) => `"${String(v).replace(/"/g, '""')}"`;
  const csv = [headers.join(","), ...rows.map((r) => headers.map((h) => esc(r[h] ?? "")).join(","))].join("\n");
  saveBlob(`${name}.csv`, new Blob([csv], { type: "text/csv;charset=utf-8;" }));
  toast.success(`${rows.length} records exported to CSV`);
}

export function downloadJsonAsExcel(name: string, rows: Row[]) {
  if (rows.length === 0) { toast.error("Nothing to export for the current filters."); return; }
  const headers = Object.keys(rows[0]!);
  const html = `<html xmlns:x="urn:schemas-microsoft-com:office:excel"><head><meta charset="utf-8" /></head><body><table border="1"><thead><tr>${headers
    .map((h) => `<th>${h}</th>`)
    .join("")}</tr></thead><tbody>${rows
    .map((r) => `<tr>${headers.map((h) => `<td>${String(r[h] ?? "")}</td>`).join("")}</tr>`)
    .join("")}</tbody></table></body></html>`;
  saveBlob(`${name}.xls`, new Blob([html], { type: "application/vnd.ms-excel" }));
  toast.success(`${rows.length} records exported to Excel`);
}

export function printPdf(title: string, rows: Row[]) {
  if (rows.length === 0) { toast.error("Nothing to export for the current filters."); return; }
  const headers = Object.keys(rows[0]!);
  const win = window.open("", "_blank", "width=1100,height=800");
  if (!win) { toast.error("Allow pop-ups to generate the PDF report."); return; }
  win.document.write(`<!doctype html><html><head><title>${title}</title><style>
    body{font-family:Inter,system-ui,sans-serif;padding:32px;color:#0f172a}
    header{display:flex;align-items:center;justify-content:space-between;border-bottom:2px solid #0ea5e9;padding-bottom:12px;margin-bottom:20px}
    h1{font-size:18px;letter-spacing:.14em;margin:0}
    small{color:#64748b}
    table{width:100%;border-collapse:collapse;font-size:11px}
    th{background:#f1f5f9;text-align:left}
    th,td{border:1px solid #e2e8f0;padding:6px 8px}
  </style></head><body>
    <header><div><h1>SATHARK</h1><small>Smarter Grievances. Smarter Governance</small></div>
    <div style="text-align:right"><strong>${title}</strong><br/><small>Generated ${new Date().toLocaleString("en-IN")}</small></div></header>
    <table><thead><tr>${headers.map((h) => `<th>${h}</th>`).join("")}</tr></thead>
    <tbody>${rows.map((r) => `<tr>${headers.map((h) => `<td>${String(r[h] ?? "")}</td>`).join("")}</tr>`).join("")}</tbody></table>
  </body></html>`);
  win.document.close();
  win.focus();
  win.print();
  toast.success("PDF report prepared for printing");
}