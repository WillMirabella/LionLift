import MapView, { Marker, Circle, Callout } from 'react-native-maps';
import { useState, useCallback } from "react";
import {
  View,
  ActivityIndicator,
  StyleSheet,
  Dimensions,
  Text,
  Pressable
} from "react-native";
import { colors } from "../constants/colors";
import UserCard, { openUserProfile } from "../components/user-card";
import MapUserIcon from "../components/map-user-icon";
import { shadowStyles } from '../constants/shadow';
import { Ionicons } from '@expo/vector-icons';
import { router, useFocusEffect } from "expo-router";
import { User } from "../models/user";
import {
  getUsers,
  getSelf,
  getAllMilesAway
} from "../services/user-service";

type Props = {
  isMini?: boolean;
  startingLongitude?: number | string | null;
  startingLatitude?: number | string | null;
};

// PSU Abington, where the map starts when there's no location to center on
const SCHOOL_LATITUDE = 40.11533;
const SCHOOL_LONGITUDE = -75.11078;

// A usable coordinate, or the fallback. A user whose address couldn't be
// found has a null location, and a null or NaN region crashes the native map.
function coordinate(value: number | string | null | undefined, fallback: number) {
  if (value === null || value === undefined || value === "") return fallback;
  const number = Number(value);
  return Number.isFinite(number) ? number : fallback;
}

export default function Map({isMini = false, startingLatitude, startingLongitude}: Props) {
  const centerLatitude = coordinate(startingLatitude, SCHOOL_LATITUDE);
  const centerLongitude = coordinate(startingLongitude, SCHOOL_LONGITUDE);
  const [users, setUsers] = useState<User[]>([]);
  const [milesAway, setMilesAway] = useState<Record<number, number | null>>({});
  const [isLoading, setLoading] = useState(true);
  const [self, setSelf] = useState<User | null>(null);
  const [pictureVersion, setPictureVersion] = useState(() => Date.now());

  useFocusEffect(
    useCallback(() => {
      let isActive = true;

      const loadData = async () => {
        try {
          const [fetchedUsers, currentUser] = await Promise.all([ getUsers(), getSelf() ]);

          if (!isActive) return;

          setUsers([...fetchedUsers, currentUser].filter((user: any) => user?.latitude != null) as User[]);
          setSelf(currentUser)
          setPictureVersion(Date.now());

          if (currentUser && fetchedUsers.length > 0) {
            const distanceMap = await getAllMilesAway(currentUser, fetchedUsers);
            if (isActive) {
              setMilesAway(distanceMap);
            }
          }
        } catch (error) {
          console.error("Error loading map data:", error);
        } finally {
          if (isActive) {
            setLoading(false);
          }
        }
      };

      loadData();

      return () => {
        isActive = false;
      };
    }, [])
  );

  if (isLoading) {
    return (
      <View style={styles.loaderContainer}>
        <ActivityIndicator size="large" color={colors.primary} />
      </View>
    );
  }

  return (
    <Pressable
      disabled={!isMini}
      onPress={() =>
        router.navigate({
          pathname: "(app)/map",
          params: {
            startingLatitude: centerLatitude,
            startingLongitude: centerLongitude,
          },
        })
      }
      style={{ flex: 1 }}
    >
      <View style={{ flex: 1 }} pointerEvents={isMini ? "none" : "auto"}>
        <MapView
          style={styles.map}
          showsPointsOfInterests={false}
          initialRegion={{
            latitude: centerLatitude,
            longitude: centerLongitude,
            latitudeDelta: isMini ? 0.25 : 0.5,
            longitudeDelta: isMini ? 0.25 : 0.5,
          }}
          region={{
            latitude: centerLatitude,
            longitude: centerLongitude,
            latitudeDelta: isMini ? 0.25 : 0.5,
            longitudeDelta: isMini ? 0.25 : 0.5,
          }}
          scrollEnabled={!isMini}
          zoomEnabled={!isMini}
          zoomTapEnabled={!isMini}
          rotateEnabled={!isMini}
          pitchEnabled={!isMini}
        >
          {/* User markers, once your own profile has loaded (it colors your marker) */}
          {self && users.map((user) => (
            <Marker
              key={`marker-${user.id}`}
              coordinate={{
                latitude: Number(user.latitude),
                longitude: Number(user.longitude),
              }}
              onCalloutPress={() =>
                user.id === self?.id
                  ? router.navigate("/(app)/personal-profile")
                  : openUserProfile(user)
              }
            >
              <MapUserIcon
                userId={user.id}
                color={user.id === self?.id ? colors.primary : colors.secondary}
                version={pictureVersion}
              />
              <Callout tooltip={false}>
                <View style={styles.userCardContainer}>
                  <UserCard
                    user={user}
                    mapMode={true}
                    milesAway={milesAway[user.id] ?? null}
                  />
                </View>
              </Callout>
            </Marker>
          ))}

          {/* User radii */}
          {users.map((user) => (
            <Circle
              key={`circle-${user.id}`}
              center={{
                latitude: Number(user.latitude),
                longitude: Number(user.longitude),
              }}
              radius={3000}
              strokeWidth={2}
              strokeColor={`${colors.secondary}80`}
              fillColor={`${colors.accent}80`}
            />
          ))}

          {/* School marker */}
          <Marker coordinate={{ latitude: 40.11533, longitude: -75.11078 }}>
            <Ionicons
              name={"school"}
              size={36}
              style={{ ...shadowStyles }}
              color={colors.secondary}
            />
            <Callout>
              <View style={styles.textContainer}>
                <Text style={styles.text}>Penn State Abington</Text>
              </View>
            </Callout>
          </Marker>
        </MapView>
      </View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  loaderContainer: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
  },
  sheet: {
    flex: 4,
    backgroundColor: colors.background,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    overflow: "hidden",
  },
  map: {
    flex: 1,
  },
  userCardContainer: {
    width: Dimensions.get("window").width * 0.85,
  },
  text: {
    fontSize: 24,
    fontWeight: "700",
    color: colors.primary,
  },
  textContainer: {
    width: Dimensions.get("window").width * 0.6,
    flexDirection: "row",
    justifyContent: "center",
  },
});
