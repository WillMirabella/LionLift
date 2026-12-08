import { View, StyleSheet, Text, Pressable } from "react-native";
import { colors } from "../constants/colors";
import { useState } from "react";

type Props = {
  label: string;
  value?: string;
  // Called on the first tap, before the value is shown. Without one there's
  // nothing to record, so the value is shown from the start.
  onReveal?: () => Promise<void> | void;
};




export default function RevealableLabeledText({
  label,
  value,
  onReveal
}: Props){
  const [revealed, setRevealed] = useState(!onReveal);

  const handlePress = async () => {
    if (onReveal) {
      try {
        await onReveal();
      } catch {
        // onReveal already told the user what went wrong; stay hidden
        return;
      }
    }
    setRevealed(true)
  };
  return (
    <View style={styles.row}>
      <Text style={styles.heading}>{label}</Text>
      <View style={{ flex: 1 }} />
      <Pressable
        onPress={handlePress}
      >
        <Text style={styles.subheading}>
          {revealed ? value ?? "-" : "Tap to Reveal"}
        </Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  row: {
    flexDirection: "row",
    alignItems: "center",
    marginVertical: 12,
  },
  heading: {
    fontSize: 18,
    fontWeight: "700",
    color: colors.primary,
  },
  subheading: {
    fontSize: 18,
    fontWeight: "500",
    color: colors.secondary,
  },
  divider: {
    height: 2,
    backgroundColor: colors.border,
    marginVertical: 12,
  },
});
