const monthFormatter = new Intl.DateTimeFormat("it-IT", {
  month: "long",
  year: "numeric",
  timeZone: "UTC",
});

export function formatAttendanceMonth(month: string) {
  return monthFormatter.format(new Date(`${month}-01T00:00:00Z`));
}
