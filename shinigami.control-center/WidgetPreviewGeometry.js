function insetWidth(containerWidth, inset) {
  return Math.max(0, Number(containerWidth) - Number(inset) * 2)
}

function remainingWidth(containerWidth, leadingWidth) {
  return Math.max(0, Number(containerWidth) - Number(leadingWidth))
}

function previewWidthBudget(headerWidth, titleWidth, titleGap, statusWidth,
    resetWidth, actionSpacing, statusVisible, resetVisible) {
  var fixedActionWidth = (statusVisible ? Number(statusWidth) : 0)
    + (resetVisible ? Number(resetWidth) : 0)
  var spacingCount = (statusVisible ? 1 : 0) + (resetVisible ? 1 : 0)
  var reservedWidth = Number(titleWidth) + Number(titleGap)
    + fixedActionWidth + Number(actionSpacing) * spacingCount
  return Math.max(0, Number(headerWidth) - reservedWidth)
}
