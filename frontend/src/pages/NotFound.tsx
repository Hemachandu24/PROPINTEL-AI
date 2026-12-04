import { Link } from "react-router-dom";
import { Compass } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Logo } from "@/components/layout/Logo";

export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-6 bg-surface px-6 text-center dark:bg-background">
      <Logo size="lg" />
      <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/10 text-primary">
        <Compass className="h-8 w-8" />
      </div>
      <div>
        <p className="font-display text-5xl font-bold tracking-tight">404</p>
        <h1 className="mt-2 font-display text-xl font-semibold">Page not found</h1>
        <p className="mt-2 max-w-md text-sm text-muted-foreground">
          The page you were looking for does not exist or has been moved.
        </p>
      </div>
      <div className="flex flex-wrap justify-center gap-3">
        <Button asChild>
          <Link to="/">Back to home</Link>
        </Button>
        <Button variant="outline" asChild>
          <Link to="/app">Go to dashboard</Link>
        </Button>
      </div>
    </div>
  );
}
