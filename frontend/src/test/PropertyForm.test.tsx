import { describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { PropertyForm, toPropertyFeatures } from "@/components/prediction/PropertyForm";
import type { FilterOptions } from "@/types";

const OPTIONS: FilterOptions = {
  cities: ["Bengaluru", "Mumbai"],
  localities_by_city: {
    Bengaluru: ["Whitefield", "Koramangala"],
    Mumbai: ["Andheri"],
  },
  property_types: ["Apartment", "Villa"],
  furnishing_status: ["Furnished", "Unfurnished"],
  source_label: "SYNTHETIC demo dataset",
};

describe("PropertyForm", () => {
  it("shows validation errors when submitted empty", async () => {
    const onSubmit = vi.fn();
    const user = userEvent.setup();
    render(<PropertyForm options={OPTIONS} onSubmit={onSubmit} />);

    await user.click(screen.getByRole("button", { name: /predict property price/i }));

    expect(await screen.findByText("City is required")).toBeInTheDocument();
    expect(screen.getByText("Built-up area is required")).toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("submits coerced numeric features", async () => {
    const onSubmit = vi.fn();
    const user = userEvent.setup();
    render(<PropertyForm options={OPTIONS} onSubmit={onSubmit} />);

    await user.selectOptions(screen.getByLabelText(/city/i), "Bengaluru");
    await user.type(screen.getByLabelText(/built-up area/i), "1450");
    await user.type(screen.getByLabelText(/bedrooms/i), "3");
    await user.click(screen.getByRole("button", { name: /predict property price/i }));

    await waitFor(() => expect(onSubmit).toHaveBeenCalledTimes(1));
    expect(onSubmit.mock.calls[0][0]).toMatchObject({
      city: "Bengaluru",
      area_sqft: 1450,
      bedrooms: 3,
    });
  });

  it("hides fields the model does not support", () => {
    render(
      <PropertyForm
        options={OPTIONS}
        supportedFeatures={{ numeric: ["area_sqft"], categorical: ["city"] }}
        onSubmit={vi.fn()}
      />,
    );
    expect(screen.queryByLabelText(/bedrooms/i)).not.toBeInTheDocument();
    expect(screen.queryByLabelText(/parking/i)).not.toBeInTheDocument();
    expect(screen.getByLabelText(/city/i)).toBeInTheDocument();
  });
});

describe("toPropertyFeatures", () => {
  it("drops empty optional fields and coerces numbers", () => {
    const features = toPropertyFeatures({
      city: "Mumbai",
      area_sqft: "900",
      bedrooms: "2",
      locality: "",
      property_type: "",
      bathrooms: "",
      balconies: "",
      age_years: "",
      parking: "",
      furnishing_status: "",
    });
    expect(features).toEqual({ city: "Mumbai", area_sqft: 900, bedrooms: 2 });
  });

  it("rejects a non-positive area", () => {
    expect(() =>
      toPropertyFeatures({
        city: "Pune",
        area_sqft: "0",
        bedrooms: "",
        locality: "",
        property_type: "",
        bathrooms: "",
        balconies: "",
        age_years: "",
        parking: "",
        furnishing_status: "",
      }),
    ).toThrow();
  });
});
