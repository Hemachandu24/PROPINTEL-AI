import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Link, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { ArrowLeft, KeyRound, MailCheck } from "lucide-react";
import { AuthLayout } from "@/components/layout/AuthLayout";
import { Button } from "@/components/ui/button";
import { FieldError, Input, Label } from "@/components/ui/input";
import { authApi } from "@/services/api";
import { extractErrorMessage } from "@/lib/api";

const requestSchema = z.object({
  email: z.string().min(1, "Email is required").email("Enter a valid email address"),
});
type RequestValues = z.infer<typeof requestSchema>;

const resetSchema = z.object({
  reset_token: z.string().min(1, "Paste the reset token"),
  new_password: z
    .string()
    .min(8, "Password must be at least 8 characters")
    .refine((v) => /[A-Za-z]/.test(v) && /\d/.test(v), {
      message: "Password must contain at least one letter and one number",
    }),
});
type ResetValues = z.infer<typeof resetSchema>;

export default function ForgotPassword() {
  const navigate = useNavigate();
  const [step, setStep] = useState<"request" | "reset">("request");
  const [email, setEmail] = useState("");
  const [devToken, setDevToken] = useState<string | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const requestForm = useForm<RequestValues>({
    resolver: zodResolver(requestSchema),
    defaultValues: { email: "" },
  });

  const resetForm = useForm<ResetValues>({
    resolver: zodResolver(resetSchema),
    defaultValues: { reset_token: "", new_password: "" },
  });

  const onRequest = async (values: RequestValues) => {
    setSubmitting(true);
    try {
      const response = await authApi.forgotPassword({ email: values.email });
      setEmail(values.email);
      setDevToken(response.reset_token ?? null);
      setNote(response.note ?? null);
      if (response.reset_token) {
        resetForm.setValue("reset_token", response.reset_token);
      }
      setStep("reset");
      toast.success(response.message);
    } catch (error) {
      toast.error(extractErrorMessage(error));
    } finally {
      setSubmitting(false);
    }
  };

  const onReset = async (values: ResetValues) => {
    setSubmitting(true);
    try {
      const response = await authApi.resetPassword({
        email,
        reset_token: values.reset_token,
        new_password: values.new_password,
      });
      toast.success(response.message);
      navigate("/login", { replace: true });
    } catch (error) {
      toast.error(extractErrorMessage(error));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AuthLayout
      title="Reset your password"
      subtitle={
        step === "request"
          ? "Enter your account email to begin the reset workflow."
          : "Enter the reset token and choose a new password."
      }
      footer={
        <Link to="/login" className="inline-flex items-center gap-1 font-semibold text-primary hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to sign in
        </Link>
      }
    >
      {step === "request" ? (
        <form onSubmit={requestForm.handleSubmit(onRequest)} className="space-y-4" noValidate>
          <div>
            <Label htmlFor="email" required>Email address</Label>
            <Input
              id="email"
              type="email"
              autoComplete="email"
              placeholder="you@example.com"
              aria-invalid={!!requestForm.formState.errors.email}
              {...requestForm.register("email")}
            />
            <FieldError message={requestForm.formState.errors.email?.message} />
          </div>
          <Button type="submit" size="lg" loading={submitting} className="w-full">
            {!submitting && <MailCheck className="h-4 w-4" />}
            Request reset token
          </Button>
        </form>
      ) : (
        <div className="space-y-5">
          {devToken ? (
            <div className="rounded-lg border border-amber-300 bg-amber-50 p-4 text-xs text-amber-900 dark:border-amber-500/40 dark:bg-amber-950/40 dark:text-amber-200">
              <p className="font-semibold">Development mode</p>
              <p className="mt-1">{note}</p>
              <p className="mt-2 break-all font-mono text-[11px]">{devToken}</p>
            </div>
          ) : (
            <div className="rounded-lg border border-border bg-muted/40 p-4 text-xs text-muted-foreground">
              If an account exists for <strong>{email}</strong>, reset instructions have been issued.
              In production the token is delivered by email, not shown here.
            </div>
          )}

          <form onSubmit={resetForm.handleSubmit(onReset)} className="space-y-4" noValidate>
            <div>
              <Label htmlFor="reset_token" required>Reset token</Label>
              <Input
                id="reset_token"
                placeholder="Paste the token you received"
                aria-invalid={!!resetForm.formState.errors.reset_token}
                {...resetForm.register("reset_token")}
              />
              <FieldError message={resetForm.formState.errors.reset_token?.message} />
            </div>
            <div>
              <Label htmlFor="new_password" required>New password</Label>
              <Input
                id="new_password"
                type="password"
                autoComplete="new-password"
                placeholder="At least 8 characters"
                aria-invalid={!!resetForm.formState.errors.new_password}
                {...resetForm.register("new_password")}
              />
              <FieldError message={resetForm.formState.errors.new_password?.message} />
            </div>
            <Button type="submit" size="lg" loading={submitting} className="w-full">
              {!submitting && <KeyRound className="h-4 w-4" />}
              Reset password
            </Button>
          </form>
        </div>
      )}
    </AuthLayout>
  );
}
