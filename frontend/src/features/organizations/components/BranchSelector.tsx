import React from "react";
import { Building2, Check, ChevronDown } from "lucide-react";
import type { BranchSummary } from "../types";

interface BranchSelectorProps {
  branches: BranchSummary[];
  selectedBranchId: string | null;
  onSelectBranch: (branchId: string) => void;
  className?: string;
}

export const BranchSelector: React.FC<BranchSelectorProps> = ({
  branches,
  selectedBranchId,
  onSelectBranch,
  className = "",
}) => {
  const [isOpen, setIsOpen] = React.useState(false);
  const selectedBranch = branches.find((b) => b.id === selectedBranchId) || branches[0];

  return (
    <div className={`relative inline-block text-left ${className}`}>
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="inline-flex items-center justify-between gap-2 px-3 py-2 text-sm font-medium bg-card border rounded-lg shadow-sm hover:bg-accent text-foreground w-full min-w-[220px]"
      >
        <div className="flex items-center gap-2 truncate">
          <Building2 className="w-4 h-4 text-primary shrink-0" />
          <div className="truncate text-left">
            <span className="font-semibold block truncate">
              {selectedBranch ? selectedBranch.name : "Select Branch"}
            </span>
            {selectedBranch && (
              <span className="text-xs text-muted-foreground block">
                {selectedBranch.branch_code || "Branch"} • {selectedBranch.city}
              </span>
            )}
          </div>
        </div>
        <ChevronDown className="w-4 h-4 text-muted-foreground shrink-0" />
      </button>

      {isOpen && (
        <div className="absolute right-0 z-50 mt-1 w-72 rounded-lg bg-popover p-1 shadow-lg border border-border">
          <div className="px-2 py-1.5 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
            Switch Clinic Branch
          </div>
          <div className="max-h-60 overflow-y-auto space-y-1">
            {branches.map((b) => {
              const isSelected = b.id === (selectedBranch?.id || "");
              return (
                <button
                  key={b.id}
                  type="button"
                  onClick={() => {
                    onSelectBranch(b.id);
                    setIsOpen(false);
                  }}
                  className={`w-full flex items-center justify-between px-3 py-2 text-sm rounded-md transition-colors text-left ${
                    isSelected
                      ? "bg-primary text-primary-foreground font-medium"
                      : "hover:bg-accent text-foreground"
                  }`}
                >
                  <div className="truncate pr-2">
                    <div className="flex items-center gap-1.5">
                      <span className="truncate">{b.name}</span>
                      {b.is_main_branch && (
                        <span className="text-[10px] bg-amber-500/20 text-amber-600 px-1.5 py-0.5 rounded font-bold">
                          HQ
                        </span>
                      )}
                    </div>
                    <span
                      className={`text-xs block ${
                        isSelected ? "text-primary-foreground/80" : "text-muted-foreground"
                      }`}
                    >
                      {b.branch_code || "Code"} • {b.city} ({b.status})
                    </span>
                  </div>
                  {isSelected && <Check className="w-4 h-4 shrink-0" />}
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
};
