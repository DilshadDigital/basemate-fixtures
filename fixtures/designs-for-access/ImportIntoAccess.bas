Attribute VB_Name = "ImportIntoAccess"
Option Compare Database
Option Explicit

' Written by Basemate. It loads the designs exported next to this file into the database
' open in Access, with Application.LoadFromText. To use it: in the Visual Basic editor,
' File > Import File... this file, then type ImportIntoAccess in the Immediate window.
' An object that has the name of one of these designs is replaced.

Public Sub ImportIntoAccess(Optional ByVal Folder As String = "")
    If Len(Folder) = 0 Then Folder = PickFolder()
    If Len(Folder) = 0 Then Exit Sub
    If Right$(Folder, 1) <> "\" Then Folder = Folder & "\"
    Dim Done As Long, Failed As Long
    LoadOne acMacro, "mcrOpenCustomers", Folder & "Macros\mcrOpenCustomers.txt", Done, Failed
    LoadOne acForm, "frmCustomers", Folder & "Forms\frmCustomers.txt", Done, Failed
    LoadOne acReport, "rptStockByCategory", Folder & "Reports\rptStockByCategory.txt", Done, Failed
    MsgBox Done & " designs loaded, " & Failed & " not loaded (see the Immediate window).", _
        IIf(Failed = 0, vbInformation, vbExclamation), "Import into Access"
End Sub

Private Sub LoadOne(ByVal ObjKind As AcObjectType, ByVal ObjName As String, ByVal FilePath As String, _
        ByRef Done As Long, ByRef Failed As Long)
    On Error GoTo NotLoaded
    Application.LoadFromText ObjKind, ObjName, FilePath
    Done = Done + 1
    Exit Sub
NotLoaded:
    Failed = Failed + 1
    Debug.Print "Not loaded: " & ObjName & " (" & FilePath & "): " & Err.Description
End Sub

Private Function PickFolder() As String
    With Application.FileDialog(4) ' msoFileDialogFolderPicker
        .Title = "Choose the folder Basemate exported"
        If .Show Then PickFolder = .SelectedItems(1)
    End With
End Function
