import { StyleSheet, Text, View } from "react-native";
import { colors } from "../../constants/colors";
import DayChip from "./day-chip";

const DAYS = ["M", "T", "W", "Th", "F"];

type Props = {
  schedule?: ([number, number] | null)[] | null;
};

export default function DaySchedule({ schedule }: Props) {
  return (
    <View
      style={{
        flexDirection: "row",
        justifyContent: "space-between",
        marginRight: -8,
        marginTop: 16,
      }}
      accessibilityRole="button"
    >
      {DAYS.map((day, index) => (
        <DayChip key={day} isOn={schedule?.[index] != null}>{day}</DayChip>
      ))}
    </View>
  );
}