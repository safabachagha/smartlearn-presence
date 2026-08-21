import { useState, useEffect, useCallback, useRef } from "react";
import {
  ShieldCheck, Users, GraduationCap, BookOpen, UploadCloud,
  Plus, UserPlus, FileSpreadsheet, CheckCircle2, AlertCircle,
  Loader2, Activity, Search, Trash2, Edit, X
} from "lucide-react";
import Layout from "../components/Layout";
import Card from "../components/Card";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api } from "../lib/api";

function KpiStat({ label, value, icon: Icon, color }) {
  return (
    <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm flex items-center justify-between">
      <div>
        <span className="text-[10px] font-extrabold uppercase tracking-wider text-slate-400">{label}</span>
        <p className="text-2xl font-black text-slate-900 mt-1">{value}</p>
      </div>
      <div className="w-10 h-10 rounded-xl flex items-center justify-center" style={{ backgroundColor: `${color}15`, color }}>
        <Icon size={20} />
      </div>
    </div>
  );
}

export default function AdminDashboard() {
  const { token } = useAuth();
  const toast = useToast();
  const [tab, setTab] = useState("classes");

  // Stats
  const [stats, setStats] = useState(null);

  // Data
  const [classes, setClasses] = useState([]);
  const [teachers, setTeachers] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);

  // Selection
  const [selectedClassId, setSelectedClassId] = useState("");
  const [selectedClassDetail, setSelectedClassDetail] = useState(null);

  // Forms
  const [showNewClass, setShowNewClass] = useState(false);
  const [className, setClassName] = useState("");
  const [classLevel, setClassLevel] = useState("1ère année");
  const [classTeacherId, setClassTeacherId] = useState("");

  const [showNewCourse, setShowNewCourse] = useState(false);
  const [courseTitle, setCourseTitle] = useState("");
  const [courseTeacherId, setCourseTeacherId] = useState("");
  const [courseClassId, setCourseClassId] = useState("");

  const [showAddStudent, setShowAddStudent] = useState(false);
  const [selectedStudentId, setSelectedStudentId] = useState("");

  const [showNewUser, setShowNewUser] = useState(false);
  const [userEmail, setUserEmail] = useState("");
  const [userName, setUserName] = useState("");
  const [userPass, setUserPass] = useState("");
  const [userRole, setUserRole] = useState("student");

  // CSV Upload
  const [courses, setCourses] = useState([]);
  const [csvFile, setCsvFile] = useState(null);
  const [uploadingCsv, setUploadingCsv] = useState(false);
  const csvInputRef = useRef(null);

  // Search & Filters for large scale (thousands of items)
  const [classSearch, setClassSearch] = useState("");
  const [classLevelFilter, setClassLevelFilter] = useState("");
  const [studentSearch, setStudentSearch] = useState("");
  const [courseSearch, setCourseSearch] = useState("");
  const [courseClassFilter, setCourseClassFilter] = useState("");
  const [courseTeacherFilter, setCourseTeacherFilter] = useState("");
  const [userSearch, setUserSearch] = useState("");
  const [userRoleFilter, setUserRoleFilter] = useState("");

  // États édition classe et cours
  const [editingClass, setEditingClass] = useState(null);
  const [editClassName, setEditClassName] = useState("");
  const [editClassLevel, setEditClassLevel] = useState("");
  const [editingCourse, setEditingCourse] = useState(null);
  const [editCourseTitle, setEditCourseTitle] = useState("");

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [statsData, classesData, teachersRes, usersRes, coursesData] = await Promise.all([
        api.getAdminStats(token).catch(() => null),
        api.getClasses(token).catch(() => []),
        api.getAdminUsers("teacher", "", token, 1, 200).catch(() => ({ items: [] })),
        api.getAdminUsers("", "", token, 1, 200).catch(() => ({ items: [] })),
        api.getCourses(null, token).catch(() => []),
      ]);
      setStats(statsData);
      setClasses(classesData || []);
      // getAdminUsers retourne maintenant { items, total, ... }
      setTeachers(teachersRes?.items || teachersRes || []);
      setUsers(usersRes?.items || usersRes || []);
      setCourses(coursesData || []);
    } catch {
      toast.error("Erreur de chargement des données d'administration.");
    } finally {
      setLoading(false);
    }
  }, [token, toast]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const loadClassDetail = useCallback(async () => {
    if (!selectedClassId) {
      setSelectedClassDetail(null);
      return;
    }
    try {
      const detail = await api.getClassDetail(selectedClassId, token);
      setSelectedClassDetail(detail);
    } catch {
      /* silencieux */
    }
  }, [selectedClassId, token]);

  useEffect(() => {
    loadClassDetail();
  }, [loadClassDetail]);

  // Handlers
  const handleCreateClass = async (e) => {
    e.preventDefault();
    if (!className.trim()) return;
    try {
      const payload = { name: className, level: classLevel };
      if (classTeacherId) payload.teacher_id = classTeacherId;
      const newCls = await api.createClass(payload, token);
      toast.success(`Classe "${newCls.name}" créée !`);
      setClassName("");
      setClassTeacherId("");
      setShowNewClass(false);
      loadAll();
    } catch (err) {
      toast.error(err.message || "Erreur de création de classe.");
    }
  };

  const handleCreateCourse = async (e) => {
    e.preventDefault();
    const targetClassId = courseClassId || selectedClassId;
    if (!courseTitle.trim() || !targetClassId) return;
    try {
      const payload = {
        title: courseTitle,
        class_id: targetClassId,
      };
      if (courseTeacherId) payload.teacher_id = courseTeacherId;

      const newCrs = await api.createCourse(payload, token);
      toast.success(`Cours "${newCrs.title}" ajouté avec succès !`);
      setCourseTitle("");
      setCourseTeacherId("");
      setCourseClassId("");
      setShowNewCourse(false);
      loadClassDetail();
      loadAll();
    } catch (err) {
      toast.error(err.message || "Erreur lors de l'ajout du cours.");
    }
  };

  const handleAssignStudent = async () => {
    if (!selectedStudentId || !selectedClassDetail?.id) return;
    try {
      await api.assignStudent(selectedClassDetail.id, selectedStudentId, token);
      toast.success("Étudiant attribué à la classe avec succès !");
      setSelectedStudentId("");
      setShowAddStudent(false);
      loadClassDetail();
      loadAll();
    } catch (err) {
      toast.error(err.message || "Erreur lors de l'attribution de l'étudiant.");
    }
  };

  const handleCreateUser = async (e) => {
    e.preventDefault();
    if (!userEmail.trim() || !userName.trim() || !userPass.trim()) return;
    try {
      await api.createAdminUser(
        { email: userEmail, full_name: userName, password: userPass, role: userRole },
        token
      );
      toast.success(`Compte ${userRole} pour ${userName} créé avec succès !`);
      setUserEmail("");
      setUserName("");
      setUserPass("");
      setShowNewUser(false);
      loadAll();
    } catch (err) {
      toast.error(err.message || "Erreur de création de compte.");
    }
  };

  const handleCsvUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingCsv(true);
    try {
      const res = await api.importStudentsCSV(selectedClassId || null, file, token);
      toast.success(
        `Importation terminée ! ${res.success_count} étudiant(s) importé(s)/mis à jour.`
      );
      if (res.errors && res.errors.length > 0) {
        toast.error(`${res.error_count} ligne(s) ignorée(s).`);
      }
      loadAll();
      loadClassDetail();
    } catch (err) {
      toast.error(err.message || "Erreur lors de l'importation du CSV.");
    } finally {
      setUploadingCsv(false);
    }
  };

  const filteredUsers = users.filter((u) => {
    const matchRole = !userRoleFilter || u.role === userRoleFilter;
    const matchSearch =
      !userSearch ||
      u.full_name.toLowerCase().includes(userSearch.toLowerCase()) ||
      u.email.toLowerCase().includes(userSearch.toLowerCase());
    return matchRole && matchSearch;
  });

  const handleEditClass = async (e) => {
    e.preventDefault();
    if (!editingClass || !editClassName.trim()) return;
    try {
      await api.updateClass(editingClass.id, { name: editClassName, level: editClassLevel }, token);
      toast.success("Classe modifiée !");
      setEditingClass(null);
      loadAll();
      if (selectedClassDetail?.id === editingClass.id) loadClassDetail();
    } catch (err) { toast.error(err.message || "Erreur."); }
  };

  const handleEditCourse = async (e) => {
    e.preventDefault();
    if (!editingCourse || !editCourseTitle.trim()) return;
    try {
      await api.updateCourse(editingCourse.id, { title: editCourseTitle }, token);
      toast.success("Cours modifié !");
      setEditingCourse(null);
      loadClassDetail();
      loadAll();
    } catch (err) { toast.error(err.message || "Erreur."); }
  };

  return (
    <Layout title="Administration Scolarité" breadcrumb="Gestion centralisée des structures">
      <div className="space-y-6">
        {/* Banner Header */}
        <div className="relative overflow-hidden bg-gradient-to-r from-primary via-red-700 to-primary-dark text-white p-6 rounded-2xl shadow-md flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          {/* Motif décoratif */}
          <div className="pointer-events-none absolute -top-8 -right-8 w-40 h-40 rounded-full bg-white/10" />
          <div className="pointer-events-none absolute -bottom-10 -left-6 w-28 h-28 rounded-full bg-white/10" />
          <div className="relative">
            <div className="flex items-center gap-2 mb-1">
              <ShieldCheck size={20} className="text-white" />
              <span className="text-[10px] font-extrabold uppercase tracking-widest text-white/80">
                Direction des Études & Scolarité
              </span>
            </div>
            <h2 className="text-lg font-black">Espace d'Administration Centralisé</h2>
            <p className="text-xs text-white/80 mt-1">
              Configurez l'organisation académique : créez les classes, assignez les enseignants et importez les étudiants en masse.
            </p>
          </div>
          <button
            onClick={() => setShowNewUser(true)}
            className="inline-flex items-center gap-2 bg-white/15 hover:bg-white/25 text-white border border-white/20 px-4 py-2.5 rounded-xl text-xs font-bold transition-all shadow-md shrink-0"
          >
            <UserPlus size={16} /> Nouveau Compte
          </button>
        </div>

        {/* KPIs Admin */}
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          <KpiStat label="Étudiants" value={stats?.total_students ?? 0} icon={Users} color="#3b82f6" />
          <KpiStat label="Enseignants" value={stats?.total_teachers ?? 0} icon={GraduationCap} color="#8b5cf6" />
          <KpiStat label="Classes" value={stats?.total_classes ?? 0} icon={GraduationCap} color="#10b981" />
          <KpiStat label="Cours" value={stats?.total_courses ?? 0} icon={BookOpen} color="#f59e0b" />
          <KpiStat label="Séances Actives" value={stats?.active_sessions ?? 0} icon={Activity} color="#ef4444" />
        </div>

        {/* Hidden CSV file input */}
        <input
          ref={csvInputRef}
          type="file"
          accept=".csv"
          onChange={handleCsvUpload}
          className="hidden"
        />

        {/* Tabs navigation */}
        <div className="flex flex-wrap rounded-xl border border-slate-200 p-1 bg-white w-full sm:w-fit shadow-sm gap-1 overflow-x-auto">
          {[
            ["classes", "Structure des Classes", GraduationCap],
            ["courses", "Gestion des Cours", BookOpen],
            ["users", "Gestion des Comptes", Users],
          ].map(([key, label, Icon]) => (
            <button
              key={key}
              onClick={() => setTab(key)}
              className={`flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-bold transition-all ${
                tab === key ? "bg-primary text-white shadow-sm" : "text-slate-600 hover:text-slate-900 hover:bg-slate-50"
              }`}
            >
              <Icon size={15} /> {label}
            </button>
          ))}
        </div>

        {/* ══ ONGLET 1 : STRUCTURE DES CLASSES ════════════════════════════════ */}
        {tab === "classes" && (
          <div className="space-y-6">
            <Card title="Structure des Classes & Promotions" icon={GraduationCap}>
              <div className="space-y-6">
                {/* En-tête d'actions et filtres de recherche */}
                <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-between gap-3 bg-slate-50 p-4 rounded-xl border border-slate-200/80">
                  <div className="flex flex-1 items-center gap-3 flex-wrap">
                    <div className="relative flex-1 min-w-[200px]">
                      <Search size={14} className="absolute left-3 top-3 text-slate-400" />
                      <input
                        type="text"
                        placeholder="Rechercher une classe (ex: 4IA2)..."
                        value={classSearch}
                        onChange={(e) => setClassSearch(e.target.value)}
                        className="w-full pl-8 pr-3.5 py-2 rounded-xl border border-slate-200 bg-white text-xs focus:border-primary outline-none"
                      />
                    </div>

                    <select
                      value={classLevelFilter}
                      onChange={(e) => setClassLevelFilter(e.target.value)}
                      className="px-3.5 py-2 rounded-xl border border-slate-200 bg-white text-xs focus:border-primary outline-none"
                    >
                      <option value="">Tous les niveaux</option>
                      <option value="1ère année">1ère année</option>
                      <option value="2ème année">2ème année</option>
                      <option value="3ème année">3ème année</option>
                      <option value="4ème année">4ème année</option>
                      <option value="5ème année">5ème année</option>
                    </select>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setShowNewClass(true)}
                      className="inline-flex items-center justify-center gap-2 bg-primary hover:bg-primary/90 text-white px-4 py-2.5 rounded-xl text-xs font-bold transition-all shadow-md shrink-0"
                    >
                      <Plus size={16} /> Créer une classe
                    </button>
                  </div>
                </div>

                {/* Grille responsive des classes */}
                {classes.length === 0 ? (
                  <p className="text-xs text-slate-400 py-8 text-center">Aucune classe créée. Cliquez sur "Créer une classe" pour commencer.</p>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                    {classes
                      .filter((cls) => {
                        const matchName = !classSearch || cls.name.toLowerCase().includes(classSearch.toLowerCase());
                        const matchLevel = !classLevelFilter || cls.level === classLevelFilter;
                        return matchName && matchLevel;
                      })
                      .map((cls) => {
                        const isSel = selectedClassId === cls.id;
                        return (
                          <div
                            key={cls.id}
                            className={`p-5 rounded-2xl border transition-all flex flex-col justify-between space-y-4 ${
                              isSel
                                ? "bg-red-50/90 border-primary ring-2 ring-primary/20 shadow-md"
                                : "bg-white border-slate-200 hover:border-slate-300 text-slate-800 shadow-sm"
                            }`}
                          >
                            <div className="space-y-2">
                              <div className="flex items-center justify-between">
                                <h3 className="text-base font-black text-slate-900">{cls.name}</h3>
                                {cls.level && (
                                  <span className={`text-[10px] font-extrabold px-2.5 py-0.5 rounded-full ${
                                    isSel ? "bg-primary text-white" : "bg-indigo-50 text-indigo-700 border border-indigo-100"
                                  }`}>
                                    {cls.level}
                                  </span>
                                )}
                              </div>
                              <p className="text-xs flex items-center gap-3 font-medium text-slate-600">
                                <span>👥 {cls.student_count || 0} étudiant(s)</span>
                                <span>·</span>
                                <span>📘 {cls.course_count || 0} cours</span>
                              </p>
                            </div>

                            <div className="pt-2 border-t border-slate-100">
                              <button
                                onClick={() => {
                                  if (isSel) {
                                    setSelectedClassId("");
                                    setSelectedClassDetail(null);
                                  } else {
                                    setSelectedClassId(cls.id);
                                  }
                                }}
                                className={`w-full py-2 px-3 rounded-xl text-xs font-bold transition-all text-center ${
                                  isSel
                                    ? "bg-primary text-white hover:bg-primary/90 shadow-sm"
                                    : "bg-indigo-50 text-indigo-700 hover:bg-indigo-100 border border-indigo-100"
                                }`}
                              >
                                {isSel ? "Masquer les détails" : "Gérer cours & étudiants"}
                              </button>
                            </div>
                          </div>
                        );
                      })}
                  </div>
                )}

                {/* Panneau de détails dépliable sous la grille */}
                {selectedClassDetail && (
                  <div className="bg-slate-50 p-6 rounded-2xl border border-slate-200 shadow-inner space-y-6 animate-in fade-in duration-200">
                    <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-b border-slate-200/80 pb-4">
                      <div>
                        <div className="flex items-center gap-2">
                          <h3 className="text-base font-black text-slate-900">{selectedClassDetail.name}</h3>
                          <button
                            onClick={() => { setEditingClass(selectedClassDetail); setEditClassName(selectedClassDetail.name); setEditClassLevel(selectedClassDetail.level || ""); }}
                            className="p-1.5 text-slate-400 hover:text-indigo-600 hover:bg-indigo-50 rounded-lg transition-colors"
                            title="Modifier le nom de la classe"
                          >
                            <Edit size={13} />
                          </button>
                          {selectedClassDetail.level && (
                            <span className="text-xs font-bold bg-indigo-100 text-indigo-800 px-2.5 py-0.5 rounded-full">
                              {selectedClassDetail.level}
                            </span>
                          )}
                        </div>
                        <p className="text-xs text-slate-500 mt-1">
                          Niveau {selectedClassDetail.level || "Non spécifié"} · {selectedClassDetail.students?.length || 0} étudiant(s) inscrit(s)
                        </p>
                      </div>

                      <div className="flex items-center gap-2 flex-wrap">
                        <button
                          onClick={() => csvInputRef.current?.click()}
                          disabled={uploadingCsv}
                          className="inline-flex items-center gap-1.5 px-3 py-2 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-bold transition-all shadow-sm shrink-0 disabled:opacity-50"
                          title={`Importer un fichier CSV d'étudiants directement dans ${selectedClassDetail.name}`}
                        >
                          <FileSpreadsheet size={14} /> {uploadingCsv ? "Import..." : "Importer CSV"}
                        </button>
                        <button
                          onClick={() => setShowNewCourse(true)}
                          className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-bold transition-all shadow-sm shrink-0"
                        >
                          <Plus size={14} /> Ajouter un cours
                        </button>
                        <button
                          onClick={() => setShowAddStudent(true)}
                          className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-primary hover:bg-primary/90 text-white rounded-xl text-xs font-bold transition-all shadow-sm shrink-0"
                        >
                          <UserPlus size={14} /> Ajouter un étudiant
                        </button>
                        <button
                          onClick={async () => {
                            if (window.confirm(`Voulez-vous vraiment supprimer la classe ${selectedClassDetail.name} ?`)) {
                              try {
                                await api.deleteClass(selectedClassDetail.id, token);
                                toast.success("Classe supprimée avec succès.");
                                setSelectedClassId("");
                                setSelectedClassDetail(null);
                                loadAll();
                              } catch(err) {
                                toast.error(err.message || "Erreur de suppression.");
                              }
                            }
                          }}
                          className="p-2 bg-rose-50 hover:bg-rose-100 text-rose-600 rounded-xl transition-all shrink-0"
                          title="Supprimer la classe"
                        >
                          <Trash2 size={18} />
                        </button>
                        <button
                          onClick={() => {
                            setSelectedClassId("");
                            setSelectedClassDetail(null);
                          }}
                          className="p-2 text-rose-500 hover:text-rose-700 bg-rose-50 hover:bg-rose-100 rounded-xl transition-all"
                          title="Fermer"
                        >
                          <X size={18} strokeWidth={3} />
                        </button>
                      </div>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      {/* Cours de la classe */}
                      <Card title="Cours structurés" icon={BookOpen}>
                        {(!selectedClassDetail.courses || selectedClassDetail.courses.length === 0) ? (
                          <p className="text-xs text-slate-400 py-4">Aucun cours rattaché pour le moment.</p>
                        ) : (
                          <div className="space-y-2 max-h-72 overflow-y-auto pr-1">
                            {selectedClassDetail.courses.map((crs) => (
                              <div key={crs.id} className="p-3 bg-white rounded-xl border border-slate-200/80 flex items-center justify-between">
                                <div>
                                  <p className="text-xs font-bold text-slate-900">{crs.title}</p>
                                  <p className="text-[11px] font-semibold text-indigo-600 mt-0.5 flex items-center gap-1">
                                    <GraduationCap size={13} />
                                    {crs.teacher_name || teachers.find(t => t.id === crs.teacher_id)?.full_name || "Enseignant non attribué"}
                                  </p>
                                </div>
                                <div className="flex items-center gap-1">
                                  <button
                                    onClick={() => { setEditingCourse(crs); setEditCourseTitle(crs.title); }}
                                    className="p-1.5 text-slate-400 hover:text-indigo-600 transition-colors bg-slate-50 rounded-lg hover:bg-indigo-50"
                                    title="Modifier ce cours"
                                  >
                                    <Edit size={13} />
                                  </button>
                                  <button
                                    onClick={async () => {
                                      if (window.confirm(`Confirmer la suppression du cours ${crs.title} ?`)) {
                                        try {
                                          await api.deleteCourse(crs.id, token);
                                          toast.success("Cours supprimé.");
                                          loadClassDetail();
                                          loadAll();
                                        } catch(err) {
                                          toast.error(err.message || "Erreur de suppression.");
                                        }
                                      }
                                    }}
                                    className="p-1.5 text-slate-400 hover:text-rose-600 transition-colors bg-slate-50 rounded-lg hover:bg-rose-50"
                                    title="Supprimer ce cours"
                                  >
                                    <Trash2 size={13} />
                                  </button>
                                </div>
                              </div>
                            ))}
                          </div>
                        )}
                      </Card>

                      {/* Étudiants inscrits */}
                      <Card title={`Étudiants inscrits (${selectedClassDetail.students?.length || 0})`} icon={Users}>
                        <div className="space-y-3">
                          <div className="relative">
                            <Search size={14} className="absolute left-3 top-2.5 text-slate-400" />
                            <input
                              type="text"
                              placeholder="Rechercher étudiant..."
                              value={studentSearch}
                              onChange={(e) => setStudentSearch(e.target.value)}
                              className="w-full pl-8 pr-3 py-1.5 rounded-xl border border-slate-200 text-xs focus:border-primary outline-none"
                            />
                          </div>

                          {(!selectedClassDetail.students || selectedClassDetail.students.length === 0) ? (
                            <p className="text-xs text-slate-400 py-4">Aucun étudiant dans cette classe.</p>
                          ) : (
                            <div className="space-y-2 max-h-60 overflow-y-auto pr-1">
                              {selectedClassDetail.students
                                .filter((st) => {
                                  return (
                                    !studentSearch ||
                                    st.full_name.toLowerCase().includes(studentSearch.toLowerCase()) ||
                                    st.email.toLowerCase().includes(studentSearch.toLowerCase())
                                  );
                                })
                                .map((st) => (
                                  <div key={st.id} className="p-2.5 bg-white rounded-xl border border-slate-200 flex items-center justify-between text-xs">
                                    <div>
                                      <p className="font-bold text-slate-900">{st.full_name}</p>
                                      <p className="text-[10px] text-slate-400">{st.email}</p>
                                    </div>
                                    <button
                                      onClick={async () => {
                                        try {
                                          await api.removeStudent(selectedClassDetail.id, st.id, token);
                                          toast.success("Étudiant retiré de la classe.");
                                          loadClassDetail();
                                          loadAll();
                                        } catch (err) {
                                          toast.error(err.message || "Erreur lors du retrait.");
                                        }
                                      }}
                                      className="p-1 text-slate-400 hover:text-rose-600 transition-colors"
                                      title="Retirer de la classe"
                                    >
                                      <Trash2 size={14} />
                                    </button>
                                  </div>
                                ))}
                            </div>
                          )}
                        </div>
                      </Card>
                    </div>
                  </div>
                )}
              </div>
            </Card>
          </div>
        )}

        {/* ══ ONGLET 2 : GESTION DES COURS (VUE CENTRALE ÉTABLISSEMENT) ════════ */}
        {tab === "courses" && (
          <div className="space-y-6">
            <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
              <div>
                <h3 className="text-base font-black text-slate-900 flex items-center gap-2">
                  <BookOpen size={18} className="text-indigo-600" /> Catalogues des Cours de l'Établissement
                </h3>
                <p className="text-xs text-slate-500 mt-1">
                  Gestion centralisée de toutes les matières dispensées dans l'université avec filtrage par classe et par enseignant.
                </p>
              </div>
              <button
                onClick={() => setShowNewCourse(true)}
                className="inline-flex items-center gap-2 bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2.5 rounded-xl text-xs font-bold transition-all shadow-md shrink-0"
              >
                <Plus size={16} /> Ajouter un cours
              </button>
            </div>

            {/* Barre de filtres pour la gestion des cours */}
            <div className="bg-white p-4 rounded-2xl border border-slate-200 shadow-sm grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div className="relative">
                <Search size={14} className="absolute left-3 top-3 text-slate-400" />
                <input
                  type="text"
                  placeholder="Rechercher par titre de cours (ex: NLP)..."
                  value={courseSearch}
                  onChange={(e) => setCourseSearch(e.target.value)}
                  className="w-full pl-8 pr-3.5 py-2 rounded-xl border border-slate-200 text-xs focus:border-indigo-600 outline-none"
                />
              </div>

              <select
                value={courseClassFilter}
                onChange={(e) => setCourseClassFilter(e.target.value)}
                className="w-full px-3.5 py-2 rounded-xl border border-slate-200 text-xs focus:border-indigo-600 outline-none"
              >
                <option value="">Toutes les classes</option>
                {classes.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({c.level})
                  </option>
                ))}
              </select>

              <select
                value={courseTeacherFilter}
                onChange={(e) => setCourseTeacherFilter(e.target.value)}
                className="w-full px-3.5 py-2 rounded-xl border border-slate-200 text-xs focus:border-indigo-600 outline-none"
              >
                <option value="">Tous les enseignants</option>
                {teachers.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.full_name} ({t.email})
                  </option>
                ))}
              </select>
            </div>

            {/* Tableau des cours */}
            <Card title="Liste complète des matières & affectations" icon={BookOpen}>
              {courses.length === 0 ? (
                <p className="text-xs text-slate-400 py-6 text-center">Aucun cours enregistré pour le moment.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-100 text-slate-400 font-extrabold uppercase text-[10px] tracking-wider">
                        <th className="py-2.5 px-3">Titre du cours</th>
                        <th className="py-2.5 px-3">Classe concernée</th>
                        <th className="py-2.5 px-3">Enseignant dispensant le cours</th>
                        <th className="py-2.5 px-3">Séances</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 font-medium text-slate-700">
                      {courses
                        .filter((crs) => {
                          const matchTitle = !courseSearch || crs.title.toLowerCase().includes(courseSearch.toLowerCase());
                          const matchClass = !courseClassFilter || crs.class_id === courseClassFilter;
                          const matchTeacher = !courseTeacherFilter || crs.teacher_id === courseTeacherFilter;
                          return matchTitle && matchClass && matchTeacher;
                        })
                        .map((crs) => {
                          const targetClass = classes.find((c) => c.id === crs.class_id);
                          const teacherName = crs.teacher_name || teachers.find((t) => t.id === crs.teacher_id)?.full_name || "Enseignant non attribué";
                          return (
                            <tr key={crs.id} className="hover:bg-slate-50/80 transition-colors">
                              <td className="py-3 px-3 font-bold text-slate-900">{crs.title}</td>
                              <td className="py-3 px-3">
                                <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-slate-100 text-slate-800 font-bold text-[11px]">
                                  <GraduationCap size={13} /> {targetClass ? targetClass.name : "Classe inconnue"}
                                  {targetClass?.level && <span className="text-[10px] text-slate-400">({targetClass.level})</span>}
                                </span>
                              </td>
                              <td className="py-3 px-3 font-semibold text-indigo-600">{teacherName}</td>
                              <td className="py-3 px-3 text-slate-500">{crs.session_count || 0} séance(s)</td>
                            </tr>
                          );
                        })}
                    </tbody>
                  </table>
                </div>
              )}
            </Card>
          </div>
        )}

        {/* ══ ONGLET 3 : GESTION DES COMPTES ═══════════════════════════════════ */}
        {tab === "users" && (
          <div className="space-y-4">
            {/* Filters */}
            <div className="bg-white p-4 rounded-2xl border border-slate-200 flex flex-col sm:flex-row items-center justify-between gap-3">
              <div className="flex items-center gap-2 w-full sm:w-auto">
                <div className="relative flex-1 sm:w-64">
                  <Search size={14} className="absolute left-3 top-3 text-slate-400" />
                  <input
                    type="text"
                    placeholder="Rechercher par nom ou email..."
                    value={userSearch}
                    onChange={(e) => setUserSearch(e.target.value)}
                    className="w-full pl-9 pr-3 py-2 border border-slate-200 rounded-xl text-xs outline-none focus:border-slate-900"
                  />
                </div>
                <select
                  value={userRoleFilter}
                  onChange={(e) => setUserRoleFilter(e.target.value)}
                  className="border border-slate-200 rounded-xl px-3 py-2 text-xs outline-none focus:border-slate-900"
                >
                  <option value="">Tous les rôles</option>
                  <option value="student">Étudiants</option>
                  <option value="teacher">Enseignants</option>
                  <option value="admin">Administrateurs</option>
                </select>
              </div>
              <span className="text-xs text-slate-500 font-bold">{filteredUsers.length} utilisateur(s) trouvé(s)</span>
            </div>

            {/* User List */}
            <Card title="Liste des Utilisateurs" icon={Users}>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-400 uppercase text-[10px] font-extrabold">
                      <th className="py-2.5 px-3">Nom & Email</th>
                      <th className="py-2.5 px-3">Rôle</th>
                      <th className="py-2.5 px-3">Date d'inscription</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {filteredUsers.map((u) => (
                      <tr key={u.id} className="hover:bg-slate-50/80 transition-colors">
                        <td className="py-2.5 px-3">
                          <p className="font-bold text-slate-900">{u.full_name}</p>
                          <p className="text-[10px] text-slate-400">{u.email}</p>
                        </td>
                        <td className="py-2.5 px-3">
                          <span className={`text-[10px] font-extrabold px-2.5 py-0.5 rounded-full ${
                            u.role === "admin"
                              ? "bg-purple-100 text-purple-800"
                              : u.role === "teacher"
                              ? "bg-indigo-100 text-indigo-800"
                              : "bg-emerald-100 text-emerald-800"
                          }`}>
                            {u.role === "admin" ? "Scolarité/Admin" : u.role === "teacher" ? "Enseignant" : "Étudiant"}
                          </span>
                        </td>
                        <td className="py-2.5 px-3 text-slate-400">
                          {new Date(u.created_at).toLocaleDateString("fr-FR")}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
          </div>
        )}

        {/* Modal Éditer Classe */}
        {editingClass && (
          <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 max-w-md w-full shadow-2xl space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-extrabold text-slate-900 flex items-center gap-2">
                  <Edit size={16} className="text-indigo-600" /> Modifier la classe
                </h3>
                <button onClick={() => setEditingClass(null)} className="p-1.5 hover:bg-slate-100 rounded-lg">
                  <X size={16} className="text-slate-400" />
                </button>
              </div>
              <form onSubmit={handleEditClass} className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Nom de la classe</label>
                  <input type="text" required value={editClassName} onChange={e => setEditClassName(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-primary outline-none" />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Niveau</label>
                  <select value={editClassLevel} onChange={e => setEditClassLevel(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-primary outline-none">
                    {["1ère année","2ème année","3ème année","4ème année","5ème année","Master 1","Master 2"].map(l => (
                      <option key={l} value={l}>{l}</option>
                    ))}
                  </select>
                </div>
                <div className="flex justify-end gap-2 pt-2">
                  <button type="button" onClick={() => setEditingClass(null)}
                    className="px-4 py-2 rounded-xl text-xs font-bold text-slate-500 hover:bg-slate-100">Annuler</button>
                  <button type="submit"
                    className="px-4 py-2 rounded-xl text-xs font-bold bg-indigo-600 text-white hover:bg-indigo-700">Enregistrer</button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Modal Éditer Cours */}
        {editingCourse && (
          <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 max-w-md w-full shadow-2xl space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-extrabold text-slate-900 flex items-center gap-2">
                  <Edit size={16} className="text-indigo-600" /> Modifier le cours
                </h3>
                <button onClick={() => setEditingCourse(null)} className="p-1.5 hover:bg-slate-100 rounded-lg">
                  <X size={16} className="text-slate-400" />
                </button>
              </div>
              <form onSubmit={handleEditCourse} className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Titre du cours</label>
                  <input type="text" required value={editCourseTitle} onChange={e => setEditCourseTitle(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-primary outline-none" />
                </div>
                <div className="flex justify-end gap-2 pt-2">
                  <button type="button" onClick={() => setEditingCourse(null)}
                    className="px-4 py-2 rounded-xl text-xs font-bold text-slate-500 hover:bg-slate-100">Annuler</button>
                  <button type="submit"
                    className="px-4 py-2 rounded-xl text-xs font-bold bg-indigo-600 text-white hover:bg-indigo-700">Enregistrer</button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Modal Créer une Classe */}        {showNewClass && (
          <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 max-w-md w-full shadow-2xl space-y-4">
              <h3 className="text-sm font-extrabold text-slate-900 flex items-center gap-2">
                <GraduationCap size={18} className="text-primary" /> Créer une classe
              </h3>
              <form onSubmit={handleCreateClass} className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Nom de la classe</label>
                  <input
                    type="text"
                    required
                    placeholder="ex: L3 Informatique A"
                    value={className}
                    onChange={(e) => setClassName(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-primary outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Niveau</label>
                  <select
                    value={classLevel}
                    onChange={(e) => setClassLevel(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-primary outline-none"
                  >
                    <option value="1ère année">1ère année</option>
                    <option value="2ème année">2ème année</option>
                    <option value="3ème année">3ème année</option>
                    <option value="4ème année">4ème année</option>
                    <option value="5ème année">5ème année</option>
                  </select>
                </div>
                <div className="flex items-center justify-end gap-2 pt-2">
                  <button type="button" onClick={() => setShowNewClass(false)} className="px-4 py-2 rounded-xl text-xs font-bold text-slate-500 hover:bg-slate-100">
                    Annuler
                  </button>
                  <button type="submit" className="px-4 py-2 rounded-xl text-xs font-bold bg-primary text-white hover:bg-primary/90">
                    Créer la classe
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Modal Créer un cours */}
        {showNewCourse && (
          <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 max-w-md w-full shadow-2xl space-y-4">
              <h3 className="text-sm font-extrabold text-slate-900 flex items-center gap-2">
                <BookOpen size={18} className="text-indigo-600" /> Ajouter un cours à une classe
              </h3>
              <form onSubmit={handleCreateCourse} className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Titre du cours</label>
                  <input
                    type="text"
                    required
                    placeholder="ex: NLP, Multimodal, Vision Par Ordinateur..."
                    value={courseTitle}
                    onChange={(e) => setCourseTitle(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-indigo-600 outline-none"
                  />
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Classe concernée</label>
                  <select
                    value={courseClassId || selectedClassId}
                    onChange={(e) => setCourseClassId(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-indigo-600 outline-none"
                  >
                    {classes.map((cls) => (
                      <option key={cls.id} value={cls.id}>
                        {cls.name} ({cls.level || "Niveau non défini"})
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Enseignant dispensant ce cours</label>
                  <select
                    value={courseTeacherId}
                    onChange={(e) => setCourseTeacherId(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-indigo-600 outline-none"
                  >
                    <option value="">-- Sélectionner l'enseignant --</option>
                    {teachers.map((t) => (
                      <option key={t.id} value={t.id}>
                        {t.full_name} ({t.email})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="flex items-center justify-end gap-2 pt-2">
                  <button type="button" onClick={() => setShowNewCourse(false)} className="px-4 py-2 rounded-xl text-xs font-bold text-slate-500 hover:bg-slate-100">
                    Annuler
                  </button>
                  <button type="submit" className="px-4 py-2 rounded-xl text-xs font-bold bg-indigo-600 text-white hover:bg-indigo-700">
                    Ajouter le cours
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Modal Ajouter un Étudiant */}
        {showAddStudent && selectedClassDetail && (
          <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 max-w-md w-full shadow-2xl space-y-4">
              <h3 className="text-sm font-extrabold text-slate-900 flex items-center gap-2">
                <UserPlus size={18} className="text-primary" /> Attribuer un étudiant à {selectedClassDetail.name}
              </h3>
              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Sélectionnez l'étudiant à ajouter</label>
                  <select
                    value={selectedStudentId}
                    onChange={(e) => setSelectedStudentId(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-primary outline-none"
                  >
                    <option value="">-- Choisir un étudiant --</option>
                    {users
                      .filter((u) => u.role === "student")
                      .map((st) => (
                        <option key={st.id} value={st.id}>
                          {st.full_name} ({st.email}) {st.class_id ? "— Déjà inscrit dans une classe" : ""}
                        </option>
                      ))}
                  </select>
                </div>

                <div className="flex items-center justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setShowAddStudent(false)}
                    className="px-4 py-2 rounded-xl text-xs font-bold text-slate-500 hover:bg-slate-100"
                  >
                    Annuler
                  </button>
                  <button
                    type="button"
                    onClick={handleAssignStudent}
                    disabled={!selectedStudentId}
                    className="px-4 py-2 rounded-xl text-xs font-bold bg-primary text-white hover:bg-primary/90 disabled:opacity-50"
                  >
                    Attribuer à la classe
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Modal Créer Utilisateur */}
        {showNewUser && (
          <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 max-w-md w-full shadow-2xl space-y-4">
              <h3 className="text-sm font-extrabold text-slate-900 flex items-center gap-2">
                <UserPlus size={18} className="text-primary" /> Créer un compte utilisateur
              </h3>
              <form onSubmit={handleCreateUser} className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Nom Complet</label>
                  <input
                    type="text"
                    required
                    placeholder="ex: Jean Dupont"
                    value={userName}
                    onChange={(e) => setUserName(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-primary outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Adresse Email</label>
                  <input
                    type="email"
                    required
                    placeholder="ex: jean.dupont@smartlearn.tn"
                    value={userEmail}
                    onChange={(e) => setUserEmail(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-primary outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Mot de passe</label>
                  <input
                    type="password"
                    required
                    placeholder="Minimum 6 caractères"
                    value={userPass}
                    onChange={(e) => setUserPass(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-primary outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Rôle</label>
                  <select
                    value={userRole}
                    onChange={(e) => setUserRole(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-primary outline-none"
                  >
                    <option value="student">Étudiant</option>
                    <option value="teacher">Enseignant</option>
                    <option value="admin">Administrateur Scolarité</option>
                  </select>
                </div>
                <div className="flex items-center justify-end gap-2 pt-2">
                  <button type="button" onClick={() => setShowNewUser(false)} className="px-4 py-2 rounded-xl text-xs font-bold text-slate-500 hover:bg-slate-100">
                    Annuler
                  </button>
                  <button type="submit" className="px-4 py-2 rounded-xl text-xs font-bold bg-primary text-white hover:bg-primary/90">
                    Créer le compte
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </Layout>
  );
}
