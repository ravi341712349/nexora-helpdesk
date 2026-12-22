import React from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";

export function Pagination({ meta, onPageChange }) {
  if (!meta || meta.total === 0) return null;
  const start = (meta.page - 1) * meta.page_size + 1;
  const end = Math.min(meta.page * meta.page_size, meta.total);

  return (
    <div className="table-pagination">
      <span>
        Showing <strong>{start}</strong>–<strong>{end}</strong> of{" "}
        <strong>{meta.total}</strong>
      </span>
      <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          disabled={meta.page <= 1}
          onClick={() => onPageChange(meta.page - 1)}
        >
          <ChevronLeft size={14} /> Prev
        </button>
        <span style={{ padding: "0 6px" }}>
          Page {meta.page} of {Math.max(meta.total_pages, 1)}
        </span>
        <button
          type="button"
          className="btn btn-secondary btn-sm"
          disabled={meta.page >= meta.total_pages}
          onClick={() => onPageChange(meta.page + 1)}
        >
          Next <ChevronRight size={14} />
        </button>
      </div>
    </div>
  );
}
