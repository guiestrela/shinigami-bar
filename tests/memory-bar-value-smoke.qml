import QtQuick
import Quickshell
import "memory" as Memory
ShellRoot {
 id: root
 QtObject { id: system; property real memUsedGiB:6.6; property real memTotalGiB:31.3; property int memPercent:21; function acquire(x){} function release(x){} }
 QtObject { id: service; property var system: system }
 QtObject { id: shell; function serviceFor(id){return id === "shinigami.telemetry" ? service : null} }
 QtObject {
  id: bar
  property var shell: shell; property bool vertical:false; property string position:"top";property int barSize:36
  property string fontFamily:"monospace";property color foreground:"white";property color barForeground:"white";property color urgent:"white"
  property var visualTokens:({v2Shell:false,pillPaddingX:9,slotHeight:28,pillHeight:24,pillRadius:12,pill:"#222",pillBorder:"#333",pillBorderWidth:1,pillShadow:"#000",shadowEnabled:false,contentGap:5,compactGap:4,labelSize:12,iconSize:15,widgetContentColor:function(s,f){return f},widgetHasFill:function(){return false},widgetFillColor:function(){return "transparent"},widgetSurfaceOpacity:function(){return 1}})
  function showTooltip(x,t){} function hideTooltip(x){} function requestPopout(x){} function releasePopout(x){}
 }
 Memory.BarWidget { id: widget; bar:bar; settings:({compact:true}) }
 Timer { interval:100;running:true;onTriggered:{
   if(widget.usedLabel !== "6.6G") {console.error("MEMORY_RED expected 6.6G got "+widget.usedLabel);Qt.exit(1);return}
   system.memUsedGiB=10.2
   if(widget.usedLabel !== "10.2G"){console.error("MEMORY_RED update "+widget.usedLabel);Qt.exit(1);return}
   console.info("MEMORY_VALUE_PASS 6.6G 10.2G");Qt.quit()
 }}
}
