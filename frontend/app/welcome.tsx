import { router } from "expo-router/build/global-state/router";
import { Fragment } from "react";
import {
  Platform,
  StyleSheet,
  StatusBar,
  Text,
  View,
} from "react-native";
import { colors } from "../constants/colors";
import BigButton from "../components/buttons/big-button";
import { KeyboardAvoidingView } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";
import Ionicons from '@expo/vector-icons/Ionicons';

function handleContinue(){
  router.replace({pathname: '/(app)/browse'});
}
export default function Welcome() {
  return (
    <Fragment>
        <StatusBar barStyle="light-content" backgroundColor={colors.secondary} />
        <SafeAreaView style={{ flex: 0, backgroundColor: colors.secondary }} />
        <View style={{ flex: 1, backgroundColor: colors.secondary }}>
          <KeyboardAvoidingView behavior={Platform.OS === "ios" ? "padding" : undefined}  style={{ flex: 1 }}>
          <View style={styles.sheet}>
              <View style={{marginTop:24}}>
                <Text style={styles.heading}>Welcome to</Text>
                <Text style={[styles.heading, {color:colors.secondary}]}>LionLift</Text>
              </View>
              <View style={{alignItems:"stretch"}}>
                <View style={{marginBottom:72}}>
                    <Text>
                      <Ionicons name={"people"} size={24} color={colors.secondary} /> 
                      <Text style={styles.boldText}> Browse </Text>
                      < Text style={styles.text}>all riders and drivers</Text>
                    </Text>
                </View>
                <View style={{marginBottom:72}}>
                    <Text>
                      <Ionicons name={"map"} size={24} color={colors.secondary} /> 
                      <Text style={styles.boldText}> Map </Text>
                      <Text style={styles.text}>your potential commutes</Text>
                    </Text>
                </View>

                <View style={{marginBottom:72}}>
                  <Text>
                    <Text style={styles.text}>Complete or edit your </Text>
                    <Ionicons name={"person"} size={24} color={colors.secondary} /> 
                    <Text style={styles.boldText}> Profile</Text>
                  </Text>
                </View>
              </View>
            <View style={{marginBottom:48}}>
              <BigButton
                text="Continue"
                onPress={() => handleContinue()}
              />
            </View>
          </View>
        </KeyboardAvoidingView>
      </View>
    </Fragment>
  );
}

const styles = StyleSheet.create({
  sheet: {
    flex: 4,
    backgroundColor: colors.background,
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    paddingHorizontal: 24,
    justifyContent:"space-between"
  },
  heading: {
    color: colors.primary,
    fontSize: 48,
    fontWeight: "bold",
  },
  text: {
    color: colors.primary,
    fontSize: 24,
  },
  boldText: {
    color: colors.secondary,
    fontSize: 24,
    fontWeight: "bold",
  },
});
