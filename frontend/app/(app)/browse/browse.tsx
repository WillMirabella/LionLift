import { useCallback, useState } from "react";
import { FlatList, View, StyleSheet, Text } from "react-native";
import UserCard from "../../../components/user-card";
import IconButton from "../../../components/buttons/icon-button";
import { SafeAreaView } from "react-native-safe-area-context";
import { GestureHandlerRootView } from "react-native-gesture-handler";
import { colors } from "../../../constants/colors";
import { useFocusEffect } from "expo-router";
import { screenStyles } from '../../../constants/screen-styles';
import { User } from "../../../models/user";
import { getSelf, getUsers, getAllMilesAway } from "../../../services/user-service";

export default function BrowseScreen() {
  const [expanded, setExpanded] = useState(false);
  const [users, setUsers] = useState<User[]>([]);
  const [milesAway, setMilesAway] = useState<Record<number, number | null>>({});

  useFocusEffect(
    useCallback(() => {
      let isActive = true;

      const loadData = async () => {
        const [fetchedUsers, currentUser] = await Promise.all([ getUsers(), getSelf() ]);

        if (!isActive) return;

        setUsers(fetchedUsers);

        if (currentUser && fetchedUsers.length > 0) {
          const distanceMap = await getAllMilesAway(currentUser, fetchedUsers);
          if (isActive) setMilesAway(distanceMap);
        }
      };

      loadData();

      return () => {
        isActive = false;
      };
    }, [])
  );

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
          <FlatList
            style={screenStyles.screen}
            contentContainerStyle={screenStyles.content}
            data={users}
            renderItem={({ item }) => <UserCard user={item} expanded={expanded} milesAway={milesAway[item["id"]]} />}
            keyExtractor={(item, index) => item["id"]}
          />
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
