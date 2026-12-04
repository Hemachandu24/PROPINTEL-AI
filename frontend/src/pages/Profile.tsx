import { useState } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { toast } from "sonner";
import { KeyRound, Save, ShieldCheck, UserCircle } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { FieldError, Input, Label, Textarea } from "@/components/ui/input";
import { useAuth } from "@/contexts/AuthContext";
import { authApi } from "@/services/api";
import { extractErrorMessage } from "@/lib/api";
import { formatDateTime } from "@/lib/format";

const profileSchema = z.object({
  full_name: z.string().min(2, "Enter your full name").max(150),
  phone: z.string().max(30).optional().or(z.literal("")),
  city: z.string().max(100).optional().or(z.literal("")),
  bio: z.string().max(1000).optional().or(z.literal("")),
});
type ProfileValues = z.infer<typeof profileSchema>;

const passwordSchema = z.object({
  current_password: z.string().min(1, "Enter your current password"),
  new_password: z
    .string()
    .min(8, "Password must be at least 8 characters")
    .refine((v) => /[A-Za-z]/.test(v) && /\d/.test(v), {
      message: "Password must contain at least one letter and one number",
    }),
});
type PasswordValues = z.infer<typeof passwordSchema>;

export default function Profile() {
  const { user, setUser, isAdmin } = useAuth();
  const [savingProfile, setSavingProfile] = useState(false);
  const [savingPassword, setSavingPassword] = useState(false);

  const profileForm = useForm<ProfileValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      full_name: user?.full_name ?? "",
      phone: user?.phone ?? "",
      city: user?.city ?? "",
      bio: user?.bio ?? "",
    },
  });

  const passwordForm = useForm<PasswordValues>({
    resolver: zodResolver(passwordSchema),
    defaultValues: { current_password: "", new_password: "" },
  });

  const onSaveProfile = async (values: ProfileValues) => {
    setSavingProfile(true);
    try {
      const updated = await authApi.updateProfile({
        full_name: values.full_name,
        phone: values.phone || null,
        city: values.city || null,
        bio: values.bio || null,
      });
      setUser(updated);
      toast.success("Profile updated.");
    } catch (error) {
      toast.error(extractErrorMessage(error));
    } finally {
      setSavingProfile(false);
    }
  };

  const onChangePassword = async (values: PasswordValues) => {
    setSavingPassword(true);
    try {
      const response = await authApi.changePassword(values);
      toast.success(response.message);
      passwordForm.reset();
    } catch (error) {
      toast.error(extractErrorMessage(error));
    } finally {
      setSavingPassword(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Profile"
        description="Manage your account details and password."
      />

      <Card>
        <CardContent className="flex flex-wrap items-center gap-4 pt-6">
          <div className="flex h-16 w-16 items-center justify-center rounded-full bg-primary text-xl font-bold text-primary-foreground">
            {(user?.full_name || user?.email || "?").slice(0, 2).toUpperCase()}
          </div>
          <div className="min-w-0">
            <p className="font-display text-lg font-semibold">{user?.full_name}</p>
            <p className="text-sm text-muted-foreground">{user?.email}</p>
            <div className="mt-2 flex flex-wrap items-center gap-2">
              <Badge variant={isAdmin ? "secondary" : "muted"}>
                {isAdmin && <ShieldCheck className="h-3 w-3" />}
                {isAdmin ? "Administrator" : "Standard user"}
              </Badge>
              <Badge variant={user?.is_active ? "success" : "destructive"}>
                {user?.is_active ? "Active" : "Inactive"}
              </Badge>
            </div>
          </div>
          <div className="ml-auto text-right text-xs text-muted-foreground">
            <p>Member since</p>
            <p className="font-medium text-foreground">{formatDateTime(user?.created_at)}</p>
            <p className="mt-1">Last login: {formatDateTime(user?.last_login_at)}</p>
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <UserCircle className="h-4 w-4 text-primary" /> Account details
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={profileForm.handleSubmit(onSaveProfile)} className="space-y-4" noValidate>
              <div>
                <Label htmlFor="full_name" required>Full name</Label>
                <Input id="full_name" {...profileForm.register("full_name")} />
                <FieldError message={profileForm.formState.errors.full_name?.message} />
              </div>
              <div>
                <Label htmlFor="phone">Phone</Label>
                <Input id="phone" placeholder="+91 90000 00000" {...profileForm.register("phone")} />
                <FieldError message={profileForm.formState.errors.phone?.message} />
              </div>
              <div>
                <Label htmlFor="city">City</Label>
                <Input id="city" placeholder="Bengaluru" {...profileForm.register("city")} />
                <FieldError message={profileForm.formState.errors.city?.message} />
              </div>
              <div>
                <Label htmlFor="bio">Bio</Label>
                <Textarea id="bio" placeholder="Tell us about your role…" {...profileForm.register("bio")} />
                <FieldError message={profileForm.formState.errors.bio?.message} />
              </div>
              <Button type="submit" loading={savingProfile}>
                {!savingProfile && <Save className="h-4 w-4" />} Save changes
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <KeyRound className="h-4 w-4 text-primary" /> Change password
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={passwordForm.handleSubmit(onChangePassword)} className="space-y-4" noValidate>
              <div>
                <Label htmlFor="current_password" required>Current password</Label>
                <Input
                  id="current_password"
                  type="password"
                  autoComplete="current-password"
                  {...passwordForm.register("current_password")}
                />
                <FieldError message={passwordForm.formState.errors.current_password?.message} />
              </div>
              <div>
                <Label htmlFor="new_password" required>New password</Label>
                <Input
                  id="new_password"
                  type="password"
                  autoComplete="new-password"
                  {...passwordForm.register("new_password")}
                />
                <FieldError message={passwordForm.formState.errors.new_password?.message} />
              </div>
              <Button type="submit" loading={savingPassword}>
                {!savingPassword && <KeyRound className="h-4 w-4" />} Update password
              </Button>
              <p className="text-xs text-muted-foreground">
                Passwords are hashed with Argon2id. The email on file cannot be changed here.
              </p>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
