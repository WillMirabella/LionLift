import { useState } from "react";
import { Image, StyleSheet, View } from "react-native";
import Ionicons from "@expo/vector-icons/Ionicons";
import { shadowStyles } from "../constants/shadow";
import { pictureSource } from "./profile-picture";

const SIZE = 40;

type Props = {
  userId: number;
  color: string;
  version: number;
};

export default function MapUserIcon({ userId, color, version }: Props) {
  const [hasPicture, setHasPicture] = useState(false);

  return (
    <View style={styles.container}>
      {!hasPicture && <Ionicons name="person" size={36} style={{ ...shadowStyles }} color={color} />}
      <Image
        style={[styles.picture, hasPicture && { borderWidth: 2, borderColor: color }]}
        source={pictureSource(userId, version)}
        onLoad={() => setHasPicture(true)}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    width: SIZE,
    height: SIZE,
    alignItems: "center",
    justifyContent: "center",
  },
  picture: {
    position: "absolute",
    width: SIZE,
    height: SIZE,
    borderRadius: SIZE / 2,
  },
});
