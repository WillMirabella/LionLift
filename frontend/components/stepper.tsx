import Ionicons from '@expo/vector-icons/Ionicons';
import { View, StyleSheet,Text} from 'react-native';
import { colors } from '../constants/colors';

type Props = {
  step: number;
  steps: number;
  dontFillPrevious?: boolean;
};

const Stepper = ({step,steps,dontFillPrevious}: Props) => {
  const elements = [];
  for (let i = 1; i <= steps; i++) {
    if(!dontFillPrevious && i<=step) elements.push(<Ionicons key={i} name="ellipse" size={16} color={colors.secondary}></Ionicons>);
    else if (dontFillPrevious && i==step) elements.push(<Ionicons key={i} name="ellipse" size={16} color={colors.secondary}></Ionicons>);
    else  elements.push(<Ionicons key={i} name="ellipse-outline" size={16} color={colors.secondary}></Ionicons>);
  }

  return <View style={styles(dontFillPrevious).container}>{elements}</View>;
}

export default Stepper;

const styles = (dontFillPrevious: boolean | undefined) => StyleSheet.create({
  container: {
    flexDirection: 'row',
    justifyContent: 'center',
    marginTop: (dontFillPrevious ?? false) ? 0 : 36,
  },
});