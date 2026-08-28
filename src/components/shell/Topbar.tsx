"use client";

import { Menu } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTitle, SheetTrigger } from "@/components/ui/sheet";
import { Sidebar } from "./Sidebar";
import { WorkspaceSelector } from "./WorkspaceSelector";
import { UserMenu } from "./UserMenu";

interface TopbarProps {
  title?: string;
}

export function Topbar({ title }: TopbarProps) {
  return (
    <header className="flex h-14 shrink-0 items-center justify-between border-b bg-background px-4 lg:px-6">
      <div className="flex items-center gap-3">
        <Sheet>
          <SheetTrigger
            render={
              <Button
                variant="ghost"
                size="icon"
                className="lg:hidden"
                aria-label="Open navigation menu"
              />
            }
          >
            <Menu className="h-5 w-5" />
          </SheetTrigger>
          <SheetContent side="left" className="w-72 p-0">
            <SheetTitle className="sr-only">Navigation</SheetTitle>
            <div className="flex h-14 items-center border-b px-4">
              <span className="text-sm font-semibold">Ad Assistant</span>
            </div>
            <Sidebar onNavigate={() => {}} />
          </SheetContent>
        </Sheet>
        {title && (
          <h1 className="text-sm font-medium text-muted-foreground lg:text-base lg:text-foreground">
            {title}
          </h1>
        )}
      </div>
      <div className="flex items-center gap-3">
        <div className="hidden sm:block">
          <WorkspaceSelector />
        </div>
        <UserMenu />
      </div>
    </header>
  );
}
