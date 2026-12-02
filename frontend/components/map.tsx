import MapView, { Marker, Circle, Callout } from 'react-native-maps';
import { useState, useEffect } from "react";
import {
  View,
  ActivityIndicator,
  StyleSheet,
  Dimensions,
  Text,
  Pressable
} from "react-native";
import { colors } from "../constants/colors";
import UserCard from "../components/user-card";
import { shadowStyles } from '../constants/shadow';
import { Ionicons } from '@expo/vector-icons';
import { router } from "expo-router";

const API_URL = process.env.EXPO_PUBLIC_API_URL;

type Props = {
  isMini?: boolean;
  startingLongitude?: number;
  startingLatitude?: number;
};

export default function Map({
  isMini = false,
  startingLatitude = 40.11533,   // Fixed: Latitude is 40.11533
  startingLongitude = -75.11078, // Fixed: Longitude is -75.11078
}: Props) {
  const [users, setUsers] = useState([]);
  const [isLoading, setLoading] = useState(true);

  useEffect(() => {
    handleGetAllUsers();
  }, []);

  const handleGetAllUsers = async () => {
    try {
      const response = await fetch(`${API_URL}/api/users/`, {
        method: 'GET',
      });

      const result = await response.json();
      setUsers(result);
    } catch (error) {
      console.error('Error submitting data:', error);
    } finally {
      setLoading(false); // Ensures loading stops even if fetch fails
    }
  };

  if (isLoading) {
    return <ActivityIndicator />;
  }

  return (
    <Pressable
      disabled={!isMini}
      onPress={() => router.navigate({pathname: "(app)/map",params: {startingLatitude:startingLatitude,startingLongitude:startingLongitude}})}
      style={{ flex: 1 }}
    >
      <View style={{ flex: 1 }} pointerEvents={isMini ? "none" : "auto"}>
        <MapView
          style={styles.map}
          showsPointsOfInterests={false}
          initialRegion={{
            latitude: startingLatitude,
            longitude: startingLongitude,
            latitudeDelta: isMini ? 0.25 : 0.50,
            longitudeDelta: isMini ? 0.25 : 0.50,
          }}
          scrollEnabled={!isMini}
          zoomEnabled={!isMini}
          zoomTapEnabled={!isMini}
          rotateEnabled={!isMini}
          pitchEnabled={!isMini}
        >
          {/* User markers */}
          {users.map((user, index) => (
            <Marker
              key={`marker-${index}`}
              coordinate={{
                latitude: Number(user["latitude"]),
                longitude: Number(user["longitude"]),
              }}
            >
              <Ionicons
                name={"person"}
                size={36}
                style={{ ...shadowStyles }}
                color={colors.secondary}
              />
              <Callout tooltip={false}>
                <View style={styles.userCardContainer}>
                  <UserCard user={user} mapMode={true} />
                </View>
              </Callout>
            </Marker>
          ))}

          {/* User radii */}
          {users.map((user, index) => (
            <Circle
              key={`circle-${index}`}
              center={{
                latitude: Number(user["latitude"]),
                longitude: Number(user["longitude"]),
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
  sheet: {
    flex: 4,
    backgroundColor: colors.background,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    overflow: 'hidden'
  },
  map: {
    flex: 1,
  },
  userCardContainer: {
    width: Dimensions.get('window').width * 0.85,
  },
  text: {
    fontSize: 24,
    fontWeight: "700",
    color: colors.primary,
  },
  textContainer: {
    width: Dimensions.get('window').width * 0.60,
    flexDirection: "row",
    justifyContent: "center"
  }
});
