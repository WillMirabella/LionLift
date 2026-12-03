import { Pressable, StyleSheet, Text } from "react-native";
import React, { useState } from 'react';
import { colors } from "../../constants/colors";
import Ionicons from '@expo/vector-icons/Ionicons';

type Props = {
  onPress: () => void;
  icon: 'settings' | 'expand' | 'contract' | 'exit' | 'pencil' | 'checkmark' | 'close' | 'arrow-back';
};

export default function IconButton({onPress, icon}: Props) {
  const [isPressed, setIsPressed] = useState(false);

  return (
    <Pressable 
      accessibilityRole="button" 
      onPressIn={() => setIsPressed(true)}
      onPressOut={() => setIsPressed(false)}
      onPress={onPress}>
      <Ionicons name={isPressed ? icon : `${icon}-outline`} style={styles.text}/>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  text: {
    color: colors.secondary,
    fontSize: 32,
    fontWeight: "bold",
  },
});