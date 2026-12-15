import Joyride, {
  type CallBackProps,
  type Styles,
} from "react-joyride";
import type { TourStep } from "./tourSteps";

export type OnboardingTourCallbackData = {
  status?: string;
  action?: string;
  type?: string;
  index?: number;
};

type OnboardingTourEngineProps = {
  steps: TourStep[];
  run: boolean;
  stepIndex: number;
  onCallback: (data: OnboardingTourCallbackData) => void | Promise<void>;
};

const JOYRIDE_STYLES: Partial<Styles> = {
  options: {
    primaryColor: "var(--theme-brand)",
    backgroundColor: "var(--theme-surface-elevated)",
    arrowColor: "var(--theme-surface-elevated)",
    textColor: "var(--theme-text)",
    overlayColor: "var(--theme-overlay)",
    zIndex: 10000,
  },
  beaconInner: {
    backgroundColor: "var(--theme-brand)",
  },
  beaconOuter: {
    // Joyride derives this value by parsing primaryColor as a hex string.
    backgroundColor: "color-mix(in srgb, var(--theme-brand) 20%, transparent)",
    borderColor: "var(--theme-brand)",
  },
  tooltip: {
    border: "1px solid var(--theme-border)",
    borderRadius: 8,
    boxShadow: "var(--theme-shadow-lg)",
    fontFamily: "var(--font-ui)",
    padding: 16,
  },
  tooltipTitle: {
    fontSize: 16,
    fontWeight: 600,
  },
  tooltipContent: {
    color: "var(--theme-text-muted)",
    fontSize: 14,
    lineHeight: 1.5,
  },
  buttonNext: {
    backgroundColor: "var(--theme-brand)",
    color: "var(--theme-on-brand)",
    fontFamily: "inherit",
    fontWeight: 600,
    minHeight: 44,
    borderRadius: 6,
    padding: "8px 16px",
    fontSize: 14,
  },
  buttonBack: {
    color: "var(--theme-link)",
    fontFamily: "inherit",
    minHeight: 44,
    marginRight: 8,
    fontSize: 14,
  },
  buttonSkip: {
    color: "var(--theme-text-muted)",
    fontFamily: "inherit",
    minHeight: 44,
    fontSize: 14,
  },
  buttonClose: {
    color: "var(--theme-text-muted)",
    fontFamily: "inherit",
  },
};

const LOCALE = {
  back: "Indietro",
  close: "Chiudi",
  last: "Fine",
  next: "Avanti",
  nextLabelWithProgress: "Avanti ({step} di {steps})",
  open: "Apri",
  skip: "Salta guida",
};

export default function OnboardingTourEngine({
  steps,
  run,
  stepIndex,
  onCallback,
}: OnboardingTourEngineProps) {
  return (
    <Joyride
      steps={steps}
      run={run}
      stepIndex={stepIndex}
      continuous
      showSkipButton
      showProgress
      scrollToFirstStep
      disableScrollParentFix
      callback={(data: CallBackProps) => { void onCallback(data); }}
      styles={JOYRIDE_STYLES}
      locale={LOCALE}
      floaterProps={{
        disableAnimation: true,
      }}
    />
  );
}
