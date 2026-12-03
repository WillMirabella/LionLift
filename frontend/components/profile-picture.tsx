import { useState } from "react";
import { Alert, Image, Pressable, StyleSheet } from "react-native";
import * as ImagePicker from "expo-image-picker";
import { ImageManipulator, SaveFormat } from "expo-image-manipulator";
import { colors } from "../constants/colors";
import { getToken } from "../api/session";

const API_URL = process.env.EXPO_PUBLIC_API_URL;
const DISPLAY_SIZE = 100;
const UPLOAD_SIZE = DISPLAY_SIZE * 3;

export function pictureSource(userId: number, version: number) {
  return {
    uri: `${API_URL}/api/users/${userId}/picture?v=${version}`,
    headers: { Authorization: `Bearer ${getToken()}` },
  };
}

type Props = {
  userId?: number;
  editable?: boolean;
};

export default function ProfilePicture({ userId, editable = false }: Props) {
  const [version, setVersion] = useState(() => Date.now());
  const [isUploading, setIsUploading] = useState(false);

  const changePicture = async () => {
    setIsUploading(true);
    try {
      const picked = await ImagePicker.launchImageLibraryAsync({
        mediaTypes: ["images"],
        allowsEditing: true,
        aspect: [1, 1],
      });
      if (picked.canceled) return;

      const resized = await ImageManipulator.manipulate(picked.assets[0].uri)
        .resize({ width: UPLOAD_SIZE })
        .renderAsync();
      const saved = await resized.saveAsync({ base64: true, compress: 0.8, format: SaveFormat.JPEG });

      const response = await fetch(`${API_URL}/api/users/me/picture`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ image: saved.base64 }),
      });
      if (!response.ok) throw new Error(`Upload failed with status ${response.status}`);

      setVersion(Date.now());
    } catch (error) {
      console.error("Error updating profile picture:", error);
      Alert.alert("Couldn't update your picture", "Please try again.");
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <Pressable
      style={[styles.picture, isUploading && styles.uploading]}
      disabled={!editable || isUploading}
      pointerEvents={editable ? "auto" : "none"}
      onPress={changePicture}
      accessibilityRole={editable ? "button" : "image"}
      accessibilityLabel={editable ? "Change profile picture" : "Profile picture"}
    >
      {userId != null && (
        <Image
          style={styles.image}
          source={pictureSource(userId, version)}
        />
      )}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  picture: {
    width: DISPLAY_SIZE,
    height: DISPLAY_SIZE,
    borderRadius: DISPLAY_SIZE / 2,
    backgroundColor: colors.border,
    overflow: "hidden",
  },
  uploading: {
    opacity: 0.5,
  },
  image: {
    width: "100%",
    height: "100%",
  },
});
