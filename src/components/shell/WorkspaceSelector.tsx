"use client";

import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useLiveData } from "@/hooks/useLiveData";
import { fetchWorkspaces } from "@/lib/data/live";
import { workspace as mockWorkspace } from "@/lib/mock/assistant";

export function WorkspaceSelector() {
  const workspaces = useLiveData(fetchWorkspaces, [mockWorkspace]);
  const current = workspaces.data[0] ?? mockWorkspace;

  return (
    <Select defaultValue={current.id} key={current.id}>
      <SelectTrigger className="h-8 w-[180px] border-none bg-muted/50 text-xs">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        {workspaces.data.map((item) => (
          <SelectItem key={item.id} value={item.id}>
            {item.name}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}
