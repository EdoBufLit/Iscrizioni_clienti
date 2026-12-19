import { FormEmailSettings } from "./FormEmailSettings";
import { FormBookingSettings } from "./FormBookingSettings";
import { FormAccessSettings } from "./FormAccessSettings";
import AccordionGroup from "../../../../components/ui/AccordionGroup";
import type { FormWorkspace } from "./useFormWorkspace";

export function FormSettingsTab(workspace: FormWorkspace["settings"]) {
  const {
    selectedFormUrl,
    publicUrl,
    copyPublicLink,
    locked,
    formDraft,
    syncFormDraft,
    hasBookingBlockField,
    ensureBookingBlockInDraft,
    selectedBookingSeriesCount,
    bookingSelectableSeries,
    bookingEventSeriesLoading,
    bookingEventSeriesError,
    selectedBookingSeriesIds,
    toggleBookingSeriesSelection,
    bookingMappingFieldOptions,
    syncBookingFieldMapping,
    mode,
    activeTemplates,
    userEmailDraft,
    setUserEmailDraft,
    savingUserEmailTemplate,
    handleSaveUserConfirmationTemplate,
    userEmailPreview,
    userEmailPreviewLoading,
    isMobile,
  } = workspace;
  const settingsAccessPanel = (
    <FormAccessSettings
      selectedFormUrl={selectedFormUrl}
      publicUrl={publicUrl}
      copyPublicLink={copyPublicLink}
      locked={locked}
      formDraft={formDraft}
      syncFormDraft={syncFormDraft}
    />
  );

  const settingsBookingPanel = (
    <FormBookingSettings
      locked={locked}
      formDraft={formDraft}
      syncFormDraft={syncFormDraft}
      hasBookingBlockField={hasBookingBlockField}
      ensureBookingBlockInDraft={ensureBookingBlockInDraft}
      selectedBookingSeriesCount={selectedBookingSeriesCount}
      bookingSelectableSeries={bookingSelectableSeries}
      bookingEventSeriesLoading={bookingEventSeriesLoading}
      bookingEventSeriesError={bookingEventSeriesError}
      selectedBookingSeriesIds={selectedBookingSeriesIds}
      toggleBookingSeriesSelection={toggleBookingSeriesSelection}
      bookingMappingFieldOptions={bookingMappingFieldOptions}
      syncBookingFieldMapping={syncBookingFieldMapping}
      mode={mode}
    />
  );

  const settingsEmailPanel = (
    <FormEmailSettings
      formDraft={formDraft}
      locked={locked}
      syncFormDraft={syncFormDraft}
      activeTemplates={activeTemplates}
      userEmailDraft={userEmailDraft}
      setUserEmailDraft={setUserEmailDraft}
      savingUserEmailTemplate={savingUserEmailTemplate}
      handleSaveUserConfirmationTemplate={handleSaveUserConfirmationTemplate}
      userEmailPreview={userEmailPreview}
      userEmailPreviewLoading={userEmailPreviewLoading}
    />
  );

  return (
    <div className="form-settings-tab space-y-5 overflow-y-auto custom-scrollbar pb-10">
      {isMobile ? (
        <AccordionGroup
          items={[
            {
              id: "access",
              title: "Accesso e notifiche",
              subtitle: "Link, visibilità, email",
              children: settingsAccessPanel,
            },
            {
              id: "booking",
              title: "Prenotazioni",
              subtitle: "Serate, mapping, auto-assegna",
              children: settingsBookingPanel,
            },
            {
              id: "email",
              title: "Notifiche email",
              subtitle: "Template e conferme",
              children: settingsEmailPanel,
            },
          ]}
        />
      ) : (
        <>
          <div>{settingsAccessPanel}</div>
          <div className="grid gap-5 xl:grid-cols-2">{settingsBookingPanel}</div>
          {settingsEmailPanel}
        </>
      )}
    </div>
  );
}
