"use client";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { workspace } from "@/lib/mock/assistant";

export function WorkspaceSelector() {
  return (
    <Select defaultValue={workspace.id}>
      <SelectTrigger className="h-8 w-[180px] border-none bg-muted/50 text-xs">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        <SelectItem value={workspace.id}>{workspace.name}</SelectItem>
      </SelectContent>
    </Select>
  );
}
