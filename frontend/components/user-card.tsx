/*
 * Component for the user card that will be displayed in the "market place"
 * This should be able to showcase the pfp of the user but also have a fallback
 * in case they do not have one. Maybe the fallback should be on the user profile side.
 */

import { View, StyleSheet, Text, Pressable } from "react-native";
import { router } from "expo-router";
import { colors } from "../constants/colors";
import DaySchedule from "./schedule/day-schedule";
import { shadowStyles } from "../constants/shadow";
import Map from "../components/map"

import type { BrowseUser } from "../services/browse-users";
import type { User } from "../models/user";

type Props = {
  user: BrowseUser | User
  expanded?: boolean;
  mapMode?: boolean;
  milesAway?: number | null;
};



export default function UserCard({ user, expanded=false, mapMode=false, milesAway=null}: Props) {
  const match = "match" in user ? user.match : null;
  const matchLabel = typeof match === "number" && Number.isFinite(match) && match >= 0 && match <= 100
    ? `${match}% match`
    : "Match unavailable";

  return (
    <Pressable 
      style={styles(mapMode).card} 
      accessibilityRole="button"
      onPress={() => {
        // navigate to the user profile page using expo router
        router.push({
          pathname: "/(app)/browse/user-profile",
          params: {
            user: JSON.stringify(user),
          },
        });
      }}
    >
        <View style={{ flexDirection: "row" }}>
            <View style={styles(mapMode).profilePicture}/>
            <View style={{ flex: 1, justifyContent: "space-between", marginVertical: 8 }}>
                <Text style={styles(mapMode).heading}>{"first_name" in user ? user.first_name : user.firstName} {"last_name" in user ? user.last_name : user.lastName}</Text>
                <Text style={styles(mapMode).subheading}>{milesAway == null ? "Distance unavailable" : `${milesAway} miles away`}</Text>
                <Text style={styles(mapMode).subheading}>{matchLabel}</Text>
            </View>
        </View>

        <DaySchedule></DaySchedule>
        
        {expanded && <View style={styles(mapMode).map}>
          <Map
            isMini={true}
            startingLatitude={"latitude" in user ? user.latitude ?? undefined : undefined}
            startingLongitude={"longitude" in user ? user.longitude ?? undefined : undefined}
          />
        </View>}
        
    </Pressable>
  );
}

const styles = (mapMode: boolean | undefined) => StyleSheet.create({
  card: {
    backgroundColor: (mapMode ?? false) ? "transparent" : colors.background,
    borderWidth: 0,
    borderColor: (mapMode ?? false) ? "transparent" : colors.secondary,
    padding: (mapMode ?? false) ? 0 : 16,
    borderRadius: (mapMode ?? false) ? 0 : 24,
    marginVertical: (mapMode ?? false) ? 0 : 12,
    ...(!(mapMode ?? false) && shadowStyles),
  },
  profilePicture: {
    width: 100,
    height: 100,
    borderRadius: 50,
    backgroundColor: colors.border,
    marginRight: 16
  },
  map: {
    minHeight: 300,
    borderRadius: 8,
    marginTop: 16,
    backgroundColor: colors.border,
  },
  heading: {
    fontSize: 24,
    fontWeight: "700",
    color: colors.primary
  },
  subheading: {
    fontSize: 18,
    fontWeight: "500",
    color: colors.secondary
  }
});

