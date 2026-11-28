from enum import StrEnum


class Program(StrEnum):
    Off = "off_mode"
    Reduced = "reduced"
    Normal = "normal"
    Comfort = "comfort"
    FixedValue = "fixed_value"
    FrostProtection = "frost_protection"
    EcoReduced = "eco_reduced"
    EcoNormal = "eco_normal"
    EcoComfort = "eco_comfort"

    @staticmethod
    def from_operation_mode(mode: int):
        match mode:
            case 0:
                return Program.Off
            case 1:
                return Program.Reduced
            case 2:
                return Program.Normal
            case 3:
                return Program.Comfort
            case 5:
                return Program.FixedValue
            case 6:
                return Program.FrostProtection
            case 7:
                return Program.EcoReduced
            case 8:
                return Program.EcoNormal
            case 9:
                return Program.EcoComfort

        return None

    @staticmethod
    def from_vitodens_operation_state(state_id: int):
        """Map the active program (State ID, Open3e enum OpStates) of a Vitodens heating circuit."""
        match state_id:
            case 0:
                return Program.Off
            case 1:
                return Program.Reduced
            case 2:
                return Program.Normal
            case 3:
                return Program.Comfort
            case 4:
                return Program.FixedValue
            case 5:
                return Program.FrostProtection
            case 6:
                return Program.EcoReduced
            case 7:
                return Program.EcoNormal
            case 8:
                return Program.EcoComfort

        # 255 means "No request", 9-11 are cooling programs that a Vitodens does not have
        return None

    def map_to_api_heating(self):
        match self:
            case Program.Off:
                return "Reduced"
            case Program.Reduced:
                return "Reduced"
            case Program.FrostProtection:
                return "Reduced"
            case Program.Comfort:
                return "Comfort"
            case Program.EcoComfort:
                return "Comfort"

        return "Standard"

    def map_to_api_cooling(self):
        match self:
            case Program.Off:
                return "Reduced"
            case Program.Reduced:
                return "Reduced"
            case Program.FrostProtection:
                return "Reduced"
            case Program.Comfort:
                return "Comfort"
            case Program.EcoComfort:
                return "Comfort"

        return "Normal"
