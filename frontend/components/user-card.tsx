/*
 * Component for the user card that will be displayed in the "market place"
 * This should be able to showcase the pfp of the user but also have a fallback
 * in case they do not have one. Maybe the fallback should be on the user profile side.
 */

import { View, StyleSheet, Text, Pressable } from "react-native";
import { router } from "expo-router";
import { Ionicons } from "@expo/vector-icons";
import { colors } from "../constants/colors";
import DaySchedule from "./schedule/day-schedule";
import { shadowStyles } from "../constants/shadow";
import Map from "../components/map"
import ProfilePicture from "../components/profile-picture";
import type { BrowseUser } from "../services/browse-users";
import type { User } from "../models/user";

type Props = {
  user: BrowseUser | User
  expanded?: boolean;
  mapMode?: boolean;
  milesAway?: number | null;
};



export function openUserProfile(user: object | string) {
  router.push({
    pathname: "/(app)/browse/user-profile",
    params: {
      user: JSON.stringify(user),
    },
  });
}

export default function UserCard({ user, expanded=false, mapMode=false, milesAway=null}: Props) {
  const match = "match" in user ? user.match : null;
  const matchLabel = typeof match === "number" && Number.isFinite(match) && match >= 0 && match <= 100
    ? `${match}% match`
    : "Match unavailable";

  return (
    <Pressable 
      style={styles(mapMode).card} 
      accessibilityRole="button"
      disabled={mapMode}
      onPress={() => openUserProfile(user)}
    >
        <View style={{ flexDirection: "row" }}>
            <View style={styles(mapMode).profilePicture}>
              <ProfilePicture userId={user["id"]} />
            </View>
            <View style={{ flex: 1, justifyContent: "space-between", marginVertical: 8 }}>
                <Text style={styles(mapMode).heading}>{user["first_name"]} {user["last_name"]}</Text>
                <Text style={styles(mapMode).subheading}>{milesAway == null ? "Distance unavailable" : `${milesAway} miles away`}</Text>
                <Text style={styles(mapMode).subheading}>{matchLabel}</Text>
            </View>
            {user["car_id"] != null && (
              <Ionicons
                name="car-outline"
                size={28}
                color={colors.secondary}
                style={styles(mapMode).driverIcon}
                accessibilityLabel="Driver"
              />
            )}
        </View>

        <DaySchedule schedule={"schedule_hours" in user ? user.schedule_hours : null} />
        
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
    marginRight: 16
  },

  map: {
    minHeight: 300,
    borderRadius: 8,
    marginTop: 16,
    backgroundColor: colors.border,
  },
  driverIcon: {
    position: "absolute",
    right: 0,
    bottom: 0,
    width: "18%",
    textAlign: "center",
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

