import { useState } from "react";
import { ScrollView, View, StyleSheet, Text } from "react-native";
import UserCard from "../../components/user-card";
import IconButton from "../../components/buttons/icon-button";
import { SafeAreaView } from "react-native-safe-area-context";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { colors } from "../../constants/colors";


export default function BrowseScreen() {
  const [expanded, setExpanded] = useState(false);
  return (
      <GestureHandlerRootView style={{ flex: 1 }}>
        <SafeAreaView
          style={styles.sheet}
          edges={["top", "left", "right"]}
        >
          <View style={styles.sheet}>
            <View style={styles.headingContainer}>
              <Text style={styles.heading}>Browse</Text>
              <IconButton
                icon={expanded ? "contract" : "expand"}
                onPress={() => setExpanded((prev) => !prev)}
              />
            </View>
            <ScrollView style={styles.cardContainer}>
              <UserCard expanded={expanded} />
              <UserCard expanded={expanded} />
            </ScrollView>
          </View>
        </SafeAreaView>
      </GestureHandlerRootView>
  );
}
const styles = StyleSheet.create({
  sheet: {
    flex: 4,
    backgroundColor: colors.background,
    overflow: 'hidden',
  },
   headingContainer: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 24,
    marginTop: 24,
    marginBottom: 12,
  },
  cardContainer: {
    paddingHorizontal:24
  },
  heading: {
    color: colors.primary,
    fontSize: 32,
    fontWeight: "bold"
  },
});
