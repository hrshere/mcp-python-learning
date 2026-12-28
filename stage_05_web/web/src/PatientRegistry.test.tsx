// @vitest-environment jsdom
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "./api";
import { PatientRegistry } from "./PatientRegistry";
import { serverConfig } from "./testConfig";
import type { Patient } from "./contracts";

vi.mock("./api", async (original) => ({
  ...await original<typeof import("./api")>(),
  api: { patients: vi.fn(), patient: vi.fn(), registerPatient: vi.fn() },
}));

const labels = serverConfig("en").labels;
const props = {
  labels, onReturn: vi.fn(), returnLabel: "Return", onSelect: vi.fn(),
  limits: serverConfig("en").patient_constraints,
};
const patient: Patient = {
  id: "abbe0000-0000-4000-8000-000000000001", display_name: "Fictional Cedar",
  local_patient_number: "DEMO-42", date_of_birth: "1990-04-12", created_at: "2026-01-01T00:00:00Z",
};

beforeEach(() => {
  vi.mocked(api.patients).mockResolvedValue({ items: [] });
  vi.mocked(api.patient).mockResolvedValue(patient);
  vi.mocked(api.registerPatient).mockResolvedValue(patient);
});
afterEach(() => { cleanup(); vi.resetAllMocks(); });

describe("fictional patient registry", () => {
  it("starts empty, searches through the API and opens server details", async () => {
    const user = userEvent.setup();
    vi.mocked(api.patients).mockImplementation(async (query) => ({ items: query ? [patient] : [] }));
    render(<PatientRegistry {...props} online />);
    await screen.findByText(labels.patient_empty);
    await user.type(screen.getByRole("searchbox", { name: labels.patient_search }), "Cedar");
    await user.click(await screen.findByRole("button", { name: /Fictional Cedar/ }));
    await waitFor(() => expect(api.patient).toHaveBeenCalledWith(patient.id, expect.any(AbortSignal)));
    expect(await screen.findByText("1990-04-12")).toBeTruthy();
    expect(api.patients).toHaveBeenCalledWith("Cedar", expect.any(AbortSignal));
    await user.click(screen.getByRole("button", { name: labels.patient_back }));
    expect(await screen.findByRole("searchbox", { name: labels.patient_search })).toBeTruthy();
  });

  it("handles duplicate registration and preserves the form for correction", async () => {
    const user = userEvent.setup();
    vi.mocked(api.registerPatient).mockRejectedValueOnce(new ApiError(409, "duplicate_patient_number"));
    render(<PatientRegistry {...props} online />);
    await user.click(await screen.findByRole("button", { name: labels.patient_register }));
    await user.type(screen.getByRole("textbox", { name: labels.patient_name }), patient.display_name);
    const number = screen.getByRole("textbox", { name: labels.patient_number });
    await user.type(number, patient.local_patient_number);
    await user.click(screen.getByRole("button", { name: labels.patient_save }));
    expect(await screen.findByRole("alert")).toHaveProperty("textContent", labels.patient_duplicate);
    expect(number.getAttribute("aria-invalid")).toBe("true");
    await user.clear(number);
    await user.type(number, "DEMO-43");
    await user.click(screen.getByRole("button", { name: labels.patient_save }));
    await waitFor(() => expect(api.registerPatient).toHaveBeenLastCalledWith({
      display_name: patient.display_name, local_patient_number: "DEMO-43", date_of_birth: null,
    }));
    expect(await screen.findByText(labels.patient_details)).toBeTruthy();
  });

  it("reports list and detail failures without showing invented records", async () => {
    vi.mocked(api.patients).mockRejectedValueOnce(new Error("offline"));
    const user = userEvent.setup();
    const view = render(<PatientRegistry {...props} online />);
    expect(await screen.findByText(labels.patient_error)).toBeTruthy();
    expect(screen.queryByText(patient.display_name)).toBeNull();
    view.unmount();
    vi.mocked(api.patients).mockResolvedValue({ items: [patient] });
    vi.mocked(api.patient).mockRejectedValueOnce(new ApiError(404, "not_found"));
    render(<PatientRegistry {...props} online />);
    await user.click(await screen.findByRole("button", { name: /Fictional Cedar/ }));
    expect(await screen.findByText(labels.patient_error)).toBeTruthy();
    expect(screen.queryByText("1990-04-12")).toBeNull();
  });

  it("does not call the registry when offline", async () => {
    render(<PatientRegistry {...props} online={false} />);
    expect((screen.getByRole("button", { name: labels.patient_register }) as HTMLButtonElement).disabled).toBe(true);
    expect(api.patients).not.toHaveBeenCalled();
  });
});
