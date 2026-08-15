import { useState, useEffect, useCallback } from "react";
import { GraduationCap, BookOpen, Plus, Users, Trash2, ArrowRight, Loader2, CheckCircle2, UserPlus, Pencil, X } from "lucide-react";
import Layout from "../components/Layout";
import Card from "../components/Card";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { api } from "../lib/api";

export default function ClassesPage() {
  const { token } = useAuth();
  const toast = useToast();

  const [classes, setClasses] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedClass, setSelectedClass] = useState(null);
  const [classStudents, setClassStudents] = useState([]);

  // Forms
  const [showNewClass, setShowNewClass] = useState(false);
  const [className, setClassName] = useState("");
  const [classLevel, setClassLevel] = useState("1ère année");

  const [showNewCourse, setShowNewCourse] = useState(false);
  const [courseTitle, setCourseTitle] = useState("");
  const [courseDesc, setCourseDesc] = useState("");

  const [allStudents, setAllStudents] = useState([]);
  const [showAddStudent, setShowAddStudent] = useState(false);
  const [selectedStudentId, setSelectedStudentId] = useState("");

  // États édition classe
  const [editingClass, setEditingClass] = useState(null);
  const [editClassName, setEditClassName] = useState("");
  const [editClassLevel, setEditClassLevel] = useState("");

  // États édition cours
  const [editingCourse, setEditingCourse] = useState(null);
  const [editCourseTitle, setEditCourseTitle] = useState("");

  const loadClasses = useCallback(async () => {
    try {
      const data = await api.getClasses(token);
      setClasses(data || []);
    } catch {
      toast.error("Erreur lors de la récupération des classes.");
    } finally {
      setLoading(false);
    }
  }, [token, toast]);

  useEffect(() => {
    loadClasses();
  }, [loadClasses]);

  const loadClassDetail = useCallback(async () => {
    if (!selectedClass?.id) return;
    try {
      const detail = await api.getClassDetail(selectedClass.id, token);
      setSelectedClass(detail);
      setClassStudents(detail.students || []);
    } catch {
      /* silencieux */
    }
  }, [selectedClass?.id, token]);

  useEffect(() => {
    loadClassDetail();
  }, [loadClassDetail]);

  const handleCreateClass = async (e) => {
    e.preventDefault();
    if (!className.trim()) return;
    try {
      const newCls = await api.createClass({ name: className, level: classLevel }, token);
      toast.success(`Classe "${newCls.name}" créée avec succès !`);
      setClassName("");
      setShowNewClass(false);
      loadClasses();
      setSelectedClass(newCls);
    } catch (err) {
      toast.error(err.message || "Erreur de création de classe.");
    }
  };

  const handleCreateCourse = async (e) => {
    e.preventDefault();
    if (!courseTitle.trim() || !selectedClass) return;
    try {
      const newCrs = await api.createCourse(
        { title: courseTitle, description: courseDesc, class_id: selectedClass.id },
        token
      );
      toast.success(`Cours "${newCrs.title}" ajouté à la classe !`);
      setCourseTitle("");
      setCourseDesc("");
      setShowNewCourse(false);
      loadClassDetail();
      loadClasses();
    } catch (err) {
      toast.error(err.message || "Erreur de création du cours.");
    }
  };

  const openAddStudentModal = async () => {
    setShowAddStudent(true);
    try {
      const students = await api.getAllStudents(token);
      setAllStudents(students || []);
    } catch {
      toast.error("Impossible de charger la liste des étudiants.");
    }
  };

  const handleAssignStudent = async () => {
    if (!selectedStudentId || !selectedClass) return;
    try {
      await api.assignStudent(selectedClass.id, selectedStudentId, token);
      toast.success("Étudiant ajouté à la classe !");
      setShowAddStudent(false);
      setSelectedStudentId("");
      loadClassDetail();
    } catch (err) {
      toast.error(err.message || "Erreur lors de l'assignation de l’étudiant.");
    }
  };

  const handleRemoveStudent = async (studentId) => {
    if (!selectedClass) return;
    try {
      await api.removeStudent(selectedClass.id, studentId, token);
      toast.success("Étudiant retiré de la classe.");
      loadClassDetail();
    } catch (err) {
      toast.error(err.message || "Erreur lors du retrait.");
    }
  };

  const handleEditClass = async (e) => {
    e.preventDefault();
    if (!editingClass || !editClassName.trim()) return;
    try {
      await api.updateClass(editingClass.id, { name: editClassName, level: editClassLevel }, token);
      toast.success("Classe modifiée avec succès !");
      setEditingClass(null);
      loadClasses();
      if (selectedClass?.id === editingClass.id) {
        loadClassDetail();
      }
    } catch (err) {
      toast.error(err.message || "Erreur de modification.");
    }
  };

  const handleEditCourse = async (e) => {
    e.preventDefault();
    if (!editingCourse || !editCourseTitle.trim()) return;
    try {
      await api.updateCourse(editingCourse.id, { title: editCourseTitle }, token);
      toast.success("Cours modifié avec succès !");
      setEditingCourse(null);
      loadClassDetail();
      loadClasses();
    } catch (err) {
      toast.error(err.message || "Erreur de modification.");
    }
  };

  const handleDeleteCourse = async (courseId, courseTitle) => {
    if (!window.confirm(`Supprimer le cours "${courseTitle}" ? Cette action est irréversible.`)) return;
    try {
      await api.deleteCourse(courseId, token);
      toast.success("Cours supprimé.");
      loadClassDetail();
      loadClasses();
    } catch (err) {
      toast.error(err.message || "Erreur de suppression.");
    }
  };

  return (
    <Layout title="Classes & Cours" breadcrumb="Gestion pédagogique">
      <div className="space-y-6">
        {/* Header bar */}
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
          <div>
            <h2 className="text-base font-extrabold text-slate-900">Gestion des Classes et Cours</h2>
            <p className="text-xs text-slate-500 mt-1">
              Organisez vos étudiants par classe et créez des cours structurés pour y attacher des séances.
            </p>
          </div>
          <button
            onClick={() => setShowNewClass(true)}
            className="inline-flex items-center gap-2 rounded-xl bg-primary hover:bg-primary/90 text-white px-4 py-2 text-xs font-bold transition-all shadow-sm shrink-0"
          >
            <Plus size={16} /> Nouvelle Classe
          </button>
        </div>

        {/* Modals */}

        {/* Modal Éditer une Classe */}
        {editingClass && (
          <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 max-w-md w-full shadow-2xl space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-extrabold text-slate-900 flex items-center gap-2">
                  <Pencil size={16} className="text-indigo-600" /> Modifier la classe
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
                <div className="flex items-center justify-end gap-2 pt-2">
                  <button type="button" onClick={() => setEditingClass(null)}
                    className="px-4 py-2 rounded-xl text-xs font-bold text-slate-500 hover:bg-slate-100">Annuler</button>
                  <button type="submit"
                    className="px-4 py-2 rounded-xl text-xs font-bold bg-indigo-600 text-white hover:bg-indigo-700">Enregistrer</button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Modal Éditer un Cours */}
        {editingCourse && (
          <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 max-w-md w-full shadow-2xl space-y-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-extrabold text-slate-900 flex items-center gap-2">
                  <Pencil size={16} className="text-indigo-600" /> Modifier le cours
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
                <div className="flex items-center justify-end gap-2 pt-2">
                  <button type="button" onClick={() => setEditingCourse(null)}
                    className="px-4 py-2 rounded-xl text-xs font-bold text-slate-500 hover:bg-slate-100">Annuler</button>
                  <button type="submit"
                    className="px-4 py-2 rounded-xl text-xs font-bold bg-indigo-600 text-white hover:bg-indigo-700">Enregistrer</button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Modal Créer une Classe */}
        {showNewClass && (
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
                    placeholder="ex: 4IA2"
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
                    <option value="Autre">Autre</option>
                  </select>
                </div>
                <div className="flex items-center justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setShowNewClass(false)}
                    className="px-4 py-2 rounded-xl text-xs font-bold text-slate-500 hover:bg-slate-100"
                  >
                    Annuler
                  </button>
                  <button
                    type="submit"
                    className="px-4 py-2 rounded-xl text-xs font-bold bg-primary text-white hover:bg-primary/90"
                  >
                    Créer la classe
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Modal Ajouter un Cours */}
        {showNewCourse && selectedClass && (
          <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 max-w-md w-full shadow-2xl space-y-4">
              <h3 className="text-sm font-extrabold text-slate-900 flex items-center gap-2">
                <BookOpen size={18} className="text-indigo-600" /> Ajouter un cours à {selectedClass.name}
              </h3>
              <form onSubmit={handleCreateCourse} className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Titre du cours</label>
                  <input
                    type="text"
                    required
                    placeholder="ex: RAG Avancé & NLP"
                    value={courseTitle}
                    onChange={(e) => setCourseTitle(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-indigo-600 outline-none"
                  />
                </div>
                <div className="flex items-center justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setShowNewCourse(false)}
                    className="px-4 py-2 rounded-xl text-xs font-bold text-slate-500 hover:bg-slate-100"
                  >
                    Annuler
                  </button>
                  <button
                    type="submit"
                    className="px-4 py-2 rounded-xl text-xs font-bold bg-indigo-600 text-white hover:bg-indigo-700"
                  >
                    Ajouter le cours
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Modal Ajouter un Étudiant */}
        {showAddStudent && selectedClass && (
          <div className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 max-w-md w-full shadow-2xl space-y-4">
              <h3 className="text-sm font-extrabold text-slate-900 flex items-center gap-2">
                <UserPlus size={18} className="text-primary" /> Attribuer un étudiant à {selectedClass.name}
              </h3>
              <div className="space-y-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 mb-1">Sélectionnez l'étudiant</label>
                  <select
                    value={selectedStudentId}
                    onChange={(e) => setSelectedStudentId(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 px-3.5 py-2 text-xs focus:border-primary outline-none"
                  >
                    <option value="">-- Choisir un étudiant --</option>
                    {allStudents.map((st) => (
                      <option key={st.id} value={st.id}>
                        {st.full_name} ({st.email}) {st.class_id ? "— Déjà inscrit" : ""}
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
                    Attribuer
                  </button>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Section Grille des Classes (Pleine Largeur) */}
        <Card title="Vos Classes & Promotions" icon={GraduationCap}>
          {loading && (
            <div className="py-12 flex justify-center text-slate-400">
              <Loader2 size={28} className="animate-spin" />
            </div>
          )}

          {!loading && classes.length === 0 && (
            <div className="py-12 text-center text-slate-400 text-xs">
              Aucune classe enregistrée. Cliquez sur "Nouvelle Classe" pour commencer.
            </div>
          )}

          {!loading && classes.length > 0 && (
            <div className="space-y-6">
              {/* Grille responsive des cartes de classe */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                {classes.map((cls) => {
                  const isSel = selectedClass?.id === cls.id;
                  return (
                    <div
                      key={cls.id}
                      className={`p-5 rounded-2xl border transition-all flex flex-col justify-between space-y-4 ${
                        isSel
                          ? "bg-red-50/90 border-primary ring-2 ring-primary/20 shadow-md"
                          : "bg-white border-slate-200/90 hover:border-slate-300 text-slate-800 shadow-sm"
                      }`}
                    >
                      <div className="space-y-2">
                        <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <h3 className="text-base font-black text-slate-900">{cls.name}</h3>
                          <button
                            onClick={(e) => { e.stopPropagation(); setEditingClass(cls); setEditClassName(cls.name); setEditClassLevel(cls.level || ""); }}
                            className="p-1 text-slate-400 hover:text-indigo-600 transition-colors"
                            title="Modifier le nom de la classe"
                          >
                            <Pencil size={13} />
                          </button>
                        </div>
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

                      {/* Actions rapides sur la carte de classe */}
                      <div className="pt-2 border-t border-slate-100 flex items-center justify-between gap-2">
                        <button
                          onClick={() => setSelectedClass(isSel ? null : cls)}
                          className={`flex-1 py-2 px-3 rounded-xl text-xs font-bold transition-all text-center ${
                            isSel
                              ? "bg-primary text-white hover:bg-primary/90 shadow-sm"
                              : "bg-indigo-50 text-indigo-700 hover:bg-indigo-100 border border-indigo-100"
                          }`}
                        >
                          {isSel ? "Masquer les détails" : "Gérer les cours & étudiants"}
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Panneau de détails dépliable directement sous la grille */}
              {selectedClass && (
                <div className="bg-slate-50 p-6 rounded-2xl border border-slate-200 shadow-inner space-y-6 animate-in fade-in duration-200">
                  <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 border-b border-slate-200/80 pb-4">
                    <div>
                      <div className="flex items-center gap-2">
                        <h3 className="text-base font-black text-slate-900">Détails de la classe : {selectedClass.name}</h3>
                        {selectedClass.level && (
                          <span className="text-xs font-bold bg-indigo-100 text-indigo-800 px-2.5 py-0.5 rounded-full">
                            {selectedClass.level}
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-500 mt-1">
                        Contient {classStudents.length} étudiant(s) inscrit(s) et {(selectedClass.courses || []).length} cours rattaché(s).
                      </p>
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => setShowNewCourse(true)}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white px-3.5 py-2 text-xs font-bold transition-all shadow-sm"
                      >
                        <Plus size={14} /> Nouveau Cours
                      </button>
                      <button
                        onClick={openAddStudentModal}
                        className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-slate-700 px-3.5 py-2 text-xs font-bold transition-all"
                      >
                        <UserPlus size={14} /> Ajouter Étudiant
                      </button>
                      <button
                        onClick={() => setSelectedClass(null)}
                        className="px-3 py-2 text-xs font-bold text-slate-500 hover:text-slate-800 underline"
                      >
                        Fermer
                      </button>
                    </div>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    {/* Cours de la classe */}
                    <Card title="Cours rattachés à cette classe" icon={BookOpen}>
                      {(!selectedClass.courses || selectedClass.courses.length === 0) ? (
                        <p className="text-xs text-slate-400 py-4">Aucun cours créé pour cette classe.</p>
                      ) : (
                        <div className="space-y-2">
                          {selectedClass.courses.map((crs) => (
                            <div
                              key={crs.id}
                              className="p-3 bg-white rounded-xl border border-slate-200 flex items-center justify-between text-xs"
                            >
                              <div>
                                <p className="font-bold text-slate-900">{crs.title}</p>
                                {crs.teacher_name && (
                                  <p className="text-[11px] font-semibold text-indigo-600 mt-0.5">
                                    👨‍🏫 {crs.teacher_name}
                                  </p>
                                )}
                              </div>
                              <div className="flex items-center gap-1">
                                <button
                                  onClick={() => { setEditingCourse(crs); setEditCourseTitle(crs.title); }}
                                  className="p-1.5 text-slate-400 hover:text-indigo-600 transition-colors rounded-lg hover:bg-indigo-50"
                                  title="Modifier le nom du cours"
                                >
                                  <Pencil size={13} />
                                </button>
                                <button
                                  onClick={() => handleDeleteCourse(crs.id, crs.title)}
                                  className="p-1.5 text-slate-400 hover:text-rose-600 transition-colors rounded-lg hover:bg-rose-50"
                                  title="Supprimer le cours"
                                >
                                  <Trash2 size={13} />
                                </button>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </Card>

                    {/* Étudiants de la classe */}
                    <Card title={`Étudiants inscrits (${classStudents.length})`} icon={Users}>
                      {classStudents.length === 0 ? (
                        <p className="text-xs text-slate-400 py-4">Aucun étudiant inscrit dans cette classe.</p>
                      ) : (
                        <div className="space-y-2 max-h-64 overflow-y-auto pr-1">
                          {classStudents.map((st) => (
                            <div
                              key={st.id}
                              className="p-2.5 bg-white rounded-xl border border-slate-200 flex items-center justify-between text-xs"
                            >
                              <div>
                                <p className="font-bold text-slate-900">{st.full_name}</p>
                                <p className="text-[10px] text-slate-400">{st.email}</p>
                              </div>
                              <button
                                onClick={() => handleRemoveStudent(st.id)}
                                className="p-1 text-slate-400 hover:text-rose-600 transition-colors"
                                title="Retirer de la classe"
                              >
                                <Trash2 size={14} />
                              </button>
                            </div>
                          ))}
                        </div>
                      )}
                    </Card>
                  </div>
                </div>
              )}
            </div>
          )}
        </Card>
      </div>
    </Layout>
  );
}
