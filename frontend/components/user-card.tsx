/*
 * Component for the user card that will be displayed in the "market place"
 * This should be able to showcase the pfp of the user but also have a fallback
 * in case they do not have one. Maybe the fallback should be on the user profile side.
 */

import { View, StyleSheet, Text } from "react-native";
import { colors } from "../constants/colors";
import { shadowStyles } from "../constants/shadow";
import type { BrowseUser } from "../services/browse-users";

type Props = {
  user?: BrowseUser;
  expanded?: boolean;
  mapMode?: boolean;
};


export default function UserCard({ user, expanded=false, mapMode=false}: Props) {

  const name = user ? [user.first_name, user.last_name].filter(Boolean).join(' ') : '';

  return (
    <View style={styles(mapMode).card}>
        <View style={{ flexDirection: "row" }}>
            <View style={styles(mapMode).profilePicture}/>
            <View style={{ flex: 1, justifyContent: "space-between", marginVertical: 8 }}>
                <Text style={styles(mapMode).heading}>{name || 'User information unavailable'}</Text>
                {user && <Text style={styles(mapMode).subheading}>
                  {user.car_id === null ? 'Rider' : 'Driver'}
                </Text>}
            </View>
        </View>

        {expanded && user && <View style={styles(mapMode).details}>
          <Text style={styles(mapMode).subheading}>{user.major || 'Major not provided'}</Text>
          <Text style={styles(mapMode).subheading}>Graduation year: {user.grad_year ?? 'Not provided'}</Text>
        </View>}

    </View>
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
  details: { marginTop: 16, gap: 8 },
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

