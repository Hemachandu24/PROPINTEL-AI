import { useMemo } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import { FieldError, Input, Label, Select } from "@/components/ui/input";
import type { FilterOptions, PropertyFeatures } from "@/types";

/** Convert "" / null / undefined to undefined, otherwise to a number. */
const optionalNumber = (opts: { min: number; max: number; int?: boolean; label: string }) =>
  z.preprocess(
    (value) => (value === "" || value === null || value === undefined ? undefined : Number(value)),
    z
      .number({ invalid_type_error: `${opts.label} must be a number` })
      .min(opts.min, `${opts.label} must be at least ${opts.min}`)
      .max(opts.max, `${opts.label} must be at most ${opts.max}`)
      .refine((n) => (opts.int ? Number.isInteger(n) : true), `${opts.label} must be a whole number`)
      .optional(),
  );

const propertySchema = z.object({
  city: z.string().min(1, "City is required"),
  locality: z.string().optional(),
  property_type: z.string().optional(),
  area_sqft: z.preprocess(
    (value) => (value === "" || value === null || value === undefined ? undefined : Number(value)),
    z
      .number({ required_error: "Built-up area is required", invalid_type_error: "Enter a valid number" })
      .positive("Area must be greater than 0")
      .max(100000, "Area looks unrealistically large"),
  ),
  bedrooms: optionalNumber({ min: 0, max: 20, int: true, label: "Bedrooms" }),
  bathrooms: optionalNumber({ min: 0, max: 20, int: true, label: "Bathrooms" }),
  balconies: optionalNumber({ min: 0, max: 10, int: true, label: "Balconies" }),
  age_years: optionalNumber({ min: 0, max: 100, int: true, label: "Property age" }),
  parking: optionalNumber({ min: 0, max: 10, int: true, label: "Parking" }),
  furnishing_status: z.string().optional(),
});

export type PropertyFormValues = z.input<typeof propertySchema>;

export const PROPERTY_FORM_DEFAULTS: PropertyFormValues = {
  city: "",
  locality: "",
  property_type: "",
  area_sqft: "",
  bedrooms: "",
  bathrooms: "",
  balconies: "",
  age_years: "",
  parking: "",
  furnishing_status: "",
};

/** Strip empty optional strings and coerce numbers into the API payload. */
export function toPropertyFeatures(values: PropertyFormValues): PropertyFeatures {
  const parsed = propertySchema.parse(values);
  const clean = (v: unknown) => (v === "" || v === undefined || v === null ? undefined : v);
  return {
    city: parsed.city,
    locality: clean(parsed.locality) as string | undefined,
    property_type: clean(parsed.property_type) as string | undefined,
    area_sqft: parsed.area_sqft,
    bedrooms: clean(parsed.bedrooms) as number | undefined,
    bathrooms: clean(parsed.bathrooms) as number | undefined,
    balconies: clean(parsed.balconies) as number | undefined,
    age_years: clean(parsed.age_years) as number | undefined,
    parking: clean(parsed.parking) as number | undefined,
    furnishing_status: clean(parsed.furnishing_status) as string | undefined,
  };
}

export function PropertyForm({
  options,
  supportedFeatures,
  defaultValues,
  onSubmit,
  submitLabel = "Predict Property Price",
  loading = false,
  compact = false,
}: {
  options: FilterOptions | null;
  supportedFeatures?: { numeric: string[]; categorical: string[] };
  defaultValues?: Partial<PropertyFormValues>;
  onSubmit: (features: PropertyFeatures) => void | Promise<void>;
  submitLabel?: string;
  loading?: boolean;
  compact?: boolean;
}) {
  const {
    register,
    handleSubmit,
    watch,
    formState: { errors },
  } = useForm<PropertyFormValues>({
    resolver: zodResolver(propertySchema),
    defaultValues: { ...PROPERTY_FORM_DEFAULTS, ...defaultValues },
    mode: "onBlur",
  });

  const city = watch("city");
  const localities = useMemo(() => {
    if (!options || !city) return [];
    return options.localities_by_city?.[city] ?? [];
  }, [options, city]);

  const supports = (feature: string) => {
    if (!supportedFeatures) return true;
    return (
      supportedFeatures.numeric.includes(feature) || supportedFeatures.categorical.includes(feature)
    );
  };

  const handleValid = (values: PropertyFormValues) => onSubmit(toPropertyFeatures(values));

  const gridCols = compact ? "sm:grid-cols-2" : "sm:grid-cols-2 lg:grid-cols-3";

  return (
    <form onSubmit={handleSubmit(handleValid)} className="space-y-5" noValidate>
      <div className={`grid grid-cols-1 gap-4 ${gridCols}`}>
        <div>
          <Label htmlFor="city" required>City</Label>
          <Select id="city" {...register("city")} aria-invalid={!!errors.city}>
            <option value="">Select a city…</option>
            {(options?.cities ?? []).map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </Select>
          <FieldError message={errors.city?.message} />
        </div>

        {supports("locality") && (
          <div>
            <Label htmlFor="locality">Locality</Label>
            <Select id="locality" {...register("locality")} disabled={!city || localities.length === 0}>
              <option value="">{city ? "Select a locality…" : "Select a city first"}</option>
              {localities.map((l) => (
                <option key={l} value={l}>{l}</option>
              ))}
            </Select>
            {city && localities.length === 0 && (
              <p className="mt-1 text-xs text-muted-foreground">No locality data for this city.</p>
            )}
          </div>
        )}

        {supports("property_type") && (
          <div>
            <Label htmlFor="property_type">Property type</Label>
            <Select id="property_type" {...register("property_type")}>
              <option value="">Select property type…</option>
              {(options?.property_types ?? []).map((t) => (
                <option key={t} value={t}>{t}</option>
              ))}
            </Select>
          </div>
        )}

        <div>
          <Label htmlFor="area_sqft" required>Built-up area (sq ft)</Label>
          <Input
            id="area_sqft"
            type="number"
            inputMode="decimal"
            placeholder="e.g. 1450"
            aria-invalid={!!errors.area_sqft}
            {...register("area_sqft")}
          />
          <FieldError message={errors.area_sqft?.message} />
        </div>

        {supports("bedrooms") && (
          <div>
            <Label htmlFor="bedrooms">Bedrooms (BHK)</Label>
            <Input id="bedrooms" type="number" placeholder="e.g. 3" {...register("bedrooms")} />
            <FieldError message={errors.bedrooms?.message as string | undefined} />
          </div>
        )}

        {supports("bathrooms") && (
          <div>
            <Label htmlFor="bathrooms">Bathrooms</Label>
            <Input id="bathrooms" type="number" placeholder="e.g. 2" {...register("bathrooms")} />
            <FieldError message={errors.bathrooms?.message as string | undefined} />
          </div>
        )}

        {supports("balconies") && (
          <div>
            <Label htmlFor="balconies">Balconies</Label>
            <Input id="balconies" type="number" placeholder="e.g. 1" {...register("balconies")} />
            <FieldError message={errors.balconies?.message as string | undefined} />
          </div>
        )}

        {supports("age_years") && (
          <div>
            <Label htmlFor="age_years">Property age (years)</Label>
            <Input id="age_years" type="number" placeholder="e.g. 5" {...register("age_years")} />
            <FieldError message={errors.age_years?.message as string | undefined} />
          </div>
        )}

        {supports("parking") && (
          <div>
            <Label htmlFor="parking">Parking spaces</Label>
            <Input id="parking" type="number" placeholder="e.g. 1" {...register("parking")} />
            <FieldError message={errors.parking?.message as string | undefined} />
          </div>
        )}

        {supports("furnishing_status") && (
          <div>
            <Label htmlFor="furnishing_status">Furnishing status</Label>
            <Select id="furnishing_status" {...register("furnishing_status")}>
              <option value="">Select furnishing…</option>
              {(options?.furnishing_status ?? []).map((f) => (
                <option key={f} value={f}>{f}</option>
              ))}
            </Select>
          </div>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-3 pt-1">
        <Button type="submit" loading={loading} size="lg">
          {submitLabel}
        </Button>
        <p className="text-xs text-muted-foreground">
          Only features supported by the trained model are requested.
        </p>
      </div>
    </form>
  );
}
